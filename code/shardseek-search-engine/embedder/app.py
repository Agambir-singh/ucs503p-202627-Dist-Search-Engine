from fastapi import FastAPI
from pydantic import BaseModel
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

MODEL_PATH = "/app/model/onnx/model.onnx"
TOKENIZER_PATH = "/app/model/tokenizer.json"
MAX_LENGTH = 256

tokenizer = Tokenizer.from_file(TOKENIZER_PATH)
pad_id = tokenizer.token_to_id("[PAD]")
tokenizer.enable_truncation(max_length=MAX_LENGTH)
tokenizer.enable_padding(pad_id=pad_id if pad_id is not None else 0, pad_token="[PAD]")

session = ort.InferenceSession(MODEL_PATH, providers=["CPUExecutionProvider"])
input_names = {inp.name for inp in session.get_inputs()}

app = FastAPI(title="ShardSeek Embedder")


class EmbedRequest(BaseModel):
    texts: list[str]


@app.get("/health")
def health():
    return {"status": "ok", "model": "sentence-transformers/all-MiniLM-L6-v2", "dimensions": 384}


@app.post("/embed")
def embed(request: EmbedRequest):
    if not request.texts:
        return {"embeddings": []}
    encodings = tokenizer.encode_batch(request.texts)
    input_ids = np.array([e.ids for e in encodings], dtype=np.int64)
    attention_mask = np.array([e.attention_mask for e in encodings], dtype=np.int64)
    feed = {}
    if "input_ids" in input_names:
        feed["input_ids"] = input_ids
    if "attention_mask" in input_names:
        feed["attention_mask"] = attention_mask
    if "token_type_ids" in input_names:
        feed["token_type_ids"] = np.array([e.type_ids for e in encodings], dtype=np.int64)

    last_hidden_state = session.run(None, feed)[0]
    mask = attention_mask[..., None].astype(np.float32)
    pooled = (last_hidden_state * mask).sum(axis=1) / np.clip(mask.sum(axis=1), 1e-9, None)
    norms = np.linalg.norm(pooled, axis=1, keepdims=True)
    normalized = pooled / np.clip(norms, 1e-9, None)
    return {"embeddings": normalized.tolist()}
