from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image as RLImage, PageBreak, Paragraph as RLParagraph, SimpleDocTemplate,
    Spacer, Table as RLTable, TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent
OUT.mkdir(exist_ok=True)
DOCX = OUT / "ShardSeek_Final_Project_Report.docx"
PDF = OUT / "ShardSeek_Final_Project_Report.pdf"
ARCH = OUT / "_architecture.png"

NAVY = "18324B"
BLUE = "DCEAF7"
PALE = "F5F8FB"
GRAY = "D9D9D9"


def font(size, bold=False):
    candidates = ["C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/calibri.ttf"]
    if bold:
        candidates = ["C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/calibrib.ttf"]
    for candidate in candidates:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def architecture_image():
    image = Image.new("RGB", (1800, 960), "white")
    draw = ImageDraw.Draw(image)
    title_font, label_font, small_font = font(46, True), font(28, True), font(22)
    draw.text((60, 36), "ShardSeek implemented runtime architecture", fill="#000000", font=title_font)

    def box(x, y, w, h, title, body, color):
        draw.rounded_rectangle((x, y, x + w, y + h), radius=18, fill=color, outline="#18324B", width=3)
        draw.text((x + 22, y + 18), title, fill="#000000", font=label_font)
        yy = y + 66
        for line in body:
            draw.text((x + 22, yy), line, fill="#202020", font=small_font)
            yy += 30

    def arrow(x1, y1, x2, y2, label=""):
        draw.line((x1, y1, x2, y2), fill="#18324B", width=4)
        draw.polygon(((x2, y2), (x2 - 18, y2 - 9), (x2 - 18, y2 + 9)), fill="#18324B")
        if label:
            draw.text(((x1 + x2) // 2 - 55, (y1 + y2) // 2 - 34), label, fill="#18324B", font=small_font)

    box(65, 265, 290, 165, "Browser UI", ["Upload text files", "Search and view results"], "#EAF2F8")
    box(465, 230, 340, 235, "Coordinator", ["Spring Boot REST API", "Ingest and synchronous index", "Fan out and merge Top-K"], "#DCEAF7")
    box(1010, 90, 650, 180, "Four shard services", ["shard-0 | shard-1 | shard-2 | shard-3", "Logical partitions selected by shard_id", "Internal REST search endpoint"], "#E9F5E9")
    box(1010, 385, 290, 180, "PostgreSQL", ["documents", "document_terms", "stored embeddings"], "#FDEDEC")
    box(1380, 385, 280, 180, "Redis", ["TTL response cache", "invalidation on ingest"], "#FFF4D6")
    box(1010, 680, 650, 180, "RabbitMQ", ["document.indexed exchange", "one durable queue per shard", "idempotent indexing event"], "#F3EAF8")
    arrow(355, 348, 465, 348, "HTTP")
    arrow(805, 310, 1010, 180, "parallel internal HTTP")
    arrow(805, 405, 1010, 475, "JPA")
    arrow(805, 430, 1380, 475, "cache")
    arrow(635, 465, 1010, 770, "event")
    arrow(1210, 680, 1210, 565, "consume")
    image.save(ARCH)


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), fill)
    tc_pr.append(shading)


def set_cell_border(cell, color=GRAY):
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = tc_pr.first_child_found_in("w:tcBorders")
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tc_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        tag = "w:" + edge
        element = borders.find(qn(tag))
        if element is None:
            element = OxmlElement(tag)
            borders.append(element)
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), "6")
        element.set(qn("w:color"), color)


def set_repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    tr_pr.append(header)


def set_keep_with_next(paragraph):
    p_pr = paragraph._p.get_or_add_pPr()
    node = OxmlElement("w:keepNext")
    p_pr.append(node)


def add_page_number(paragraph):
    paragraph.add_run("Page ")
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    paragraph._p.append(field)


def style_run(run, size=None, bold=None, italic=None, color=None):
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
    run._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
    if size:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def paragraph(doc, text="", style=None, align=None, space_after=6, first_indent=False):
    p = doc.add_paragraph(style=style)
    if text:
        r = p.add_run(text)
        style_run(r)
    if align is not None:
        p.alignment = align
    fmt = p.paragraph_format
    fmt.space_after = Pt(space_after)
    fmt.line_spacing = 1.25
    if first_indent:
        fmt.first_line_indent = Cm(0.75)
    return p


def heading(doc, text, level=1):
    p = doc.add_paragraph(style=f"Heading {level}")
    p.add_run(text)
    p.paragraph_format.space_before = Pt(12 if level == 1 else 8)
    p.paragraph_format.space_after = Pt(6)
    set_keep_with_next(p)
    return p


def bullet(doc, text):
    p = doc.add_paragraph(style="List Bullet")
    r = p.add_run(text)
    style_run(r)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.18
    return p


def report_table(doc, headers, rows, widths=None):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    table.autofit = False
    row = table.rows[0]
    set_repeat_table_header(row)
    for i, text in enumerate(headers):
        cell = row.cells[i]
        set_cell_shading(cell, NAVY)
        set_cell_border(cell)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(text)
        style_run(r, 9, True, color="FFFFFF")
        if widths:
            cell.width = Cm(widths[i])
    for row_values in rows:
        cells = table.add_row().cells
        for i, text in enumerate(row_values):
            cell = cells[i]
            set_cell_border(cell)
            if len(table.rows) % 2 == 1:
                set_cell_shading(cell, PALE)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.space_before = Pt(2)
            r = p.add_run(str(text))
            style_run(r, 9)
            if widths:
                cell.width = Cm(widths[i])
    paragraph(doc, "", space_after=2)
    return table


def caption(doc, text):
    p = paragraph(doc, text, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=9)
    for run in p.runs:
        style_run(run, 9, italic=True)
    return p


def add_body(doc, text):
    p = paragraph(doc, text, first_indent=True)
    for run in p.runs:
        style_run(run, 11)
    return p


def add_reference(doc, text):
    p = paragraph(doc, text, space_after=4)
    p.paragraph_format.left_indent = Cm(0.5)
    p.paragraph_format.first_line_indent = Cm(-0.5)
    for run in p.runs:
        style_run(run, 10)


def build():
    architecture_image()
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.top_margin, sec.bottom_margin = Cm(2.3), Cm(2.0)
    sec.left_margin, sec.right_margin = Cm(2.5), Cm(2.5)
    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Times New Roman"
    normal._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
    normal._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
    normal.font.size = Pt(11)
    for level, size in [(1, 15), (2, 12), (3, 11)]:
        st = styles[f"Heading {level}"]
        st.font.name = "Times New Roman"
        st._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
        st._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
        st.font.size = Pt(size)
        st.font.bold = True
        st.font.color.rgb = RGBColor(0, 0, 0)
    styles["Title"].font.name = "Times New Roman"
    styles["Title"].font.size = Pt(22)
    styles["Title"].font.color.rgb = RGBColor(0, 0, 0)

    footer = sec.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = footer.add_run("ShardSeek Final Project Report | ")
    style_run(r, 9)
    add_page_number(footer)
    for run in footer.runs:
        style_run(run, 9)

    # Cover page
    logo = ROOT / "assets" / "tiet-logo.png"
    if logo.exists():
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(logo), width=Cm(3.1))
    paragraph(doc, "UCS503 Software Engineering Project", align=WD_ALIGN_PARAGRAPH.CENTER, space_after=12)
    title = doc.add_paragraph(style="Title")
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = title.add_run("ShardSeek Final Project Report")
    style_run(r, 22, True)
    paragraph(doc, "Distributed Document Search with Hybrid Ranking", align=WD_ALIGN_PARAGRAPH.CENTER, space_after=22)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Final implementation report")
    style_run(r, 14, italic=True)
    paragraph(doc, "", space_after=20)
    cover_lines = [
        "Submitted by",
        "1024240002  Nityam Mantri",
        "1024240021  Hitesh",
        "1024240032  Agambir Singh",
        "",
        "Submitted to",
        "Dr. Jeelani Asif",
        "",
        "Department of Computer Science and Engineering",
        "Thapar Institute of Engineering and Technology, Patiala",
        "Academic Year 2026-2027",
    ]
    for line in cover_lines:
        p = paragraph(doc, line, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4)
        for run in p.runs:
            style_run(run, 12, bold=line in ("Submitted by", "Submitted to"))
    doc.add_page_break()

    # Abstract and outline
    heading(doc, "Abstract", 1)
    add_body(doc, "ShardSeek is a document search system implemented in Java and Spring Boot. It accepts UTF-8 text documents through a browser interface or REST API, normalizes and tokenizes the content, persists the document and its term statistics in PostgreSQL, and returns ranked results through a hybrid ranking pipeline. The final implementation extends the earlier single-node prototype with a coordinator and four logical shard services, Redis-backed response caching, RabbitMQ indexing events, PostgreSQL persistence, and a deterministic vector representation that supplements BM25 keyword scoring.")
    add_body(doc, "The coordinator assigns each document to one of four shard identifiers, indexes it synchronously so that it is immediately searchable, publishes an idempotent indexing event, and fans out a query to the shard services. Each shard filters its logical partition and returns candidate results; the coordinator merges duplicate-free results and applies the requested Top-K limit. The report records the implemented architecture, data model, ranking design, observable end-to-end behaviour, and the remaining boundaries of the current build. It does not claim a pretrained neural embedding model, separate physical storage per shard, or performance measurements that were not reproduced for this final version.")
    heading(doc, "Report Outline", 1)
    report_table(doc, ["Section", "Contents"], [
        ["Chapter 1", "Introduction, problem statement, objectives, and scope"],
        ["Chapter 2", "Final system design, architecture, data model, and interfaces"],
        ["Chapter 3", "Implementation of ingestion, indexing, ranking, shards, cache, and messaging"],
        ["Chapter 4", "Completed work, functional validation, observations, and constraints"],
        ["Chapter 5", "Conclusion and future work"],
        ["Appendix", "API summary and deployment configuration"],
    ], [3.0, 12.0])
    doc.add_page_break()

    # Chapter 1
    heading(doc, "Chapter 1 Introduction", 1)
    heading(doc, "1.1 Background and Problem Statement", 2)
    add_body(doc, "Search is a fundamental capability for systems that collect reports, notes, logs, and other textual records. A basic database substring query cannot provide term-frequency weighting, length normalization, result snippets, or ranked multi-term retrieval. A single service can also become a bottleneck when the collection or query volume increases. ShardSeek was developed to make the indexing and ranking pipeline explicit while keeping it accessible through a small browser interface and REST API.")
    add_body(doc, "The project addresses four related needs: persistent storage of source documents and term statistics, efficient lexical retrieval, a mechanism for repeated-query caching, and an architecture that can divide the collection into logical search partitions. The final implementation uses PostgreSQL for durable records, Redis for response caching, RabbitMQ for indexing notifications, and four shard processes coordinated by a Spring Boot service.")
    heading(doc, "1.2 Final Objectives", 2)
    report_table(doc, ["Objective", "Final status", "Implemented evidence"], [
        ["Ingest text documents", "Completed", "Multipart and JSON endpoints accept text, create document records, and return indexed metadata."],
        ["Build persistent inverted index", "Completed", "One document_terms row is stored for each distinct normalized term with its frequency."],
        ["Rank keyword results", "Completed", "BM25 with k1=1.5 and b=0.75 produces ordered Top-K results and matched-term snippets."],
        ["Add vector signal", "Completed with scope limit", "A 256-dimensional signed hashing representation is stored and cosine similarity contributes to ranking."],
        ["Run four shards", "Completed as logical partitions", "Coordinator, shard-0, shard-1, shard-2, and shard-3 are defined in Compose and queried concurrently."],
        ["Cache and event notification", "Completed", "Redis TTL cache is invalidated on ingestion; RabbitMQ distributes idempotent indexing events."],
    ], [4.6, 3.1, 7.3])
    heading(doc, "1.3 Scope", 2)
    add_body(doc, "The supported ingestion path treats files as UTF-8 text. The browser interface accepts .txt, .md, .csv, .json, .html, .htm, .xml, and .log files. It does not parse binary formats such as PDF, DOCX, scanned images, or arbitrary media. The project is therefore a full-text document search implementation, not a general document-extraction service.")

    # Chapter 2
    doc.add_page_break()
    heading(doc, "Chapter 2 Final System Design", 1)
    heading(doc, "2.1 Implemented Architecture", 2)
    add_body(doc, "The final deployment contains one coordinator service and four shard services running the same Spring Boot application with different role and shard identifier settings. The coordinator exposes the user-facing API on port 8080. For a search request, it issues concurrent internal HTTP requests to each shard and merges the returned candidates by document identifier before retaining the highest scoring results. PostgreSQL is shared by these services and is filtered by shard_id during a shard search.")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(ARCH), width=Cm(15.6))
    caption(doc, "Figure 2.1 Implemented runtime architecture. The four services provide logical partitions over shared PostgreSQL storage.")
    heading(doc, "2.2 Components and Responsibilities", 2)
    report_table(doc, ["Component", "Responsibility", "Implemented technology"], [
        ["Browser UI", "Uploads files, sends queries, shows metrics and ranked result cards.", "Static HTML, CSS, and JavaScript served by Spring Boot"],
        ["SearchController", "Exposes document, search, document-view, metrics, and internal shard-search endpoints.", "Spring MVC REST controller"],
        ["DistributedSearchService", "Ingests documents, calculates scores, caches results, coordinates shard fan-out, and merges Top-K results.", "Java service with JPA, Redis, RabbitMQ, and HttpClient"],
        ["Shard services", "Run logical-partition searches using the service shard identifier.", "Four Compose services"],
        ["PostgreSQL", "Stores documents, token counts, shard IDs, serialized vectors, and term frequencies.", "PostgreSQL 16"],
        ["Redis", "Stores serialized search responses under a five-minute default TTL.", "Redis 7"],
        ["RabbitMQ", "Publishes document.indexed events to durable per-shard queues.", "RabbitMQ management image"],
    ], [3.1, 7.6, 4.3])
    heading(doc, "2.3 Data Model", 2)
    add_body(doc, "The documents table stores a UUID identifier, original title, full content, media type, creation time, assigned shard_id, token count, and serialized embedding. The document_terms table stores the normalized term, its frequency in a document, and a copied shard_id. It enforces one row per document-term pair and indexes term with shard_id, which supports per-shard postings lookup. This model represents the persistent inverted index: a term lookup returns the postings needed for BM25 scoring.")
    report_table(doc, ["Table", "Relevant fields", "Purpose"], [
        ["documents", "id, title, content, media_type, created_at, shard_id, token_count, embedding", "Durable source document and ranking metadata."],
        ["document_terms", "document_id, term, term_frequency, shard_id", "Posting records for lexical search and shard filtering."],
        ["Redis key space", "search:v2:<normalized query>:<limit>", "Cached serialized response with configurable TTL."],
        ["RabbitMQ queues", "shardseek.indexer.0 through shardseek.indexer.3", "Durable notifications for target shard indexing."],
    ], [3.1, 6.0, 5.9])
    heading(doc, "2.4 Interfaces", 2)
    add_body(doc, "The public API provides POST /api/documents for multipart file upload, POST /api/documents/text for JSON text insertion, GET /api/search for ranked retrieval, GET /api/documents/{id} for a stored document, and GET /api/metrics for counters and role information. GET /api/internal/search is reserved for coordinator-to-shard requests. Search limits are constrained to one through fifty results.")

    # Chapter 3
    doc.add_page_break()
    heading(doc, "Chapter 3 Implementation", 1)
    heading(doc, "3.1 Document Ingestion and Persistent Indexing", 2)
    add_body(doc, "For every uploaded file, the controller decodes the byte stream as UTF-8 and passes the title and content to the service layer. TextAnalyzer lowercases the text, extracts alphanumeric word tokens, and applies stop-word filtering. The service creates a UUID and maps it to a shard with floorMod(UUID.hashCode(), shardCount). It then persists the document, its token count, and its vector representation in PostgreSQL.")
    add_body(doc, "The service calculates a frequency map of distinct normalized terms and writes a document_terms record for each term. Index construction occurs in the same request transaction rather than being deferred to the message broker. A newly uploaded document is therefore searchable when the upload request completes. The broker event remains part of the design as an idempotent notification and retry path. On application startup, the coordinator also scans documents without term records and rebuilds any missing index entries.")
    heading(doc, "3.2 Lexical Retrieval with BM25", 2)
    add_body(doc, "The query is normalized by the same analyzer used during ingestion. For every unique query term, the service retrieves matching term-statistics records and calculates a BM25 contribution using k1 = 1.5 and b = 0.75. The calculation uses the term frequency, the document token count, the average candidate-document length, and inverse document frequency. Scores are summed per document. The response includes the title, a contextual snippet, matched terms, and final score.")
    p = paragraph(doc, "BM25(d,q) = sum over query terms of IDF(t) x [ tf(t,d) x 2.5 / (tf(t,d) + 1.5 x (0.25 + 0.75 x |d| / avgdl)) ]", align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)
    for run in p.runs:
        style_run(run, 10, italic=True)
    heading(doc, "3.3 Vector Representation and Hybrid Ranking", 2)
    add_body(doc, "The final system stores a 256-dimensional vector for every document. The vector is produced by signed hashing: each normalized token is mapped to a dimension using its Java hash code, contributes either +1 or -1, and the completed vector is L2-normalized. A query is processed by the same function. Cosine similarity is calculated against stored document vectors, and candidates with a similarity below 0.12 are excluded from the vector candidate set.")
    add_body(doc, "The final score is 0.72 x BM25 score plus 0.28 x cosine similarity. This design gives exact lexical evidence the larger weight while allowing the vector signal to contribute another retrieval path. The representation is deterministic, local, and has no external model dependency. It should be understood as a compact hashing embedding rather than a pretrained language-model embedding: it does not reliably represent synonymy or broader semantic meaning.")
    heading(doc, "3.4 Logical Sharding and Query Coordination", 2)
    add_body(doc, "Compose defines one coordinator and four shards. When configured as coordinator, the service creates four CompletableFuture tasks and calls each shard's internal search endpoint. A shard receives the same query but restricts document and posting candidates to its configured shard_id. The coordinator deduplicates by document ID, retains the greater score if an identifier occurs twice, sorts the merged candidates, and applies the user limit. If no shard replies during startup, the coordinator has a local shared-index fallback so a transient startup race does not turn a valid search into an empty result.")
    heading(doc, "3.5 Cache and Message Queue", 2)
    add_body(doc, "Search responses are serialized in Redis with keys based on the normalized query and requested limit. The default expiration is 300 seconds. Document ingestion clears prior search keys so a fresh upload can be found immediately rather than waiting for cache expiration. RabbitMQ uses the shardseek.documents topic exchange and the document.indexed routing key. Each shard has a durable queue named for its shard number. The indexing worker checks that an event is intended for its own shard and the index-builder returns early if records already exist, making event handling safe to repeat.")
    heading(doc, "3.6 Browser Interface", 2)
    add_body(doc, "The original browser interface was preserved. It offers multi-file selection, a search input, visible latency and document counters, result cards, matched terms, snippets, and a document viewer. The user interface calls the REST API and does not implement ranking itself. This keeps the visible workflow stable while the backend changed from the early prototype's local setup to the final containerized runtime.")

    # Chapter 4
    doc.add_page_break()
    heading(doc, "Chapter 4 Results and Evaluation", 1)
    heading(doc, "4.1 Completed Work", 2)
    add_body(doc, "The final build satisfies the core end-to-end workflow: upload a text document, persist its content and index records, create and store a vector representation, query through the coordinator, obtain ranked results, and retrieve the complete document. The implementation also contains operational features that were future work in the prototype stage: PostgreSQL persistence, Redis cache integration, RabbitMQ indexing notifications, and Compose services for the coordinator plus four shards.")
    report_table(doc, ["Workflow step", "Observed final behaviour"], [
        ["Upload", "A multipart text upload creates a UUID-backed document with an assigned shard identifier."],
        ["Index", "Term-frequency records are written synchronously, so an accepted upload is immediately searchable."],
        ["Vector", "A normalized 256-value signed-hash vector is encoded and stored with the document."],
        ["Search", "Exact normalized terms retrieve postings and generate BM25 candidates; vector candidates are also considered."],
        ["Distribution", "The coordinator calls all configured shard endpoints concurrently and merges results."],
        ["Document access", "A ranked result can be followed by GET /api/documents/{id} to obtain its stored content."],
    ], [4.2, 10.8])
    heading(doc, "4.2 Functional Validation", 2)
    add_body(doc, "A final end-to-end check used a newly inserted text document containing a distinctive exact token. The upload endpoint accepted the document, PostgreSQL held a non-empty stored vector and the document's term records, and a search for that token returned the document as a result. The subsequent document endpoint returned the same stored content. This check confirms the complete ingest-store-index-search-retrieve path for the current final build.")
    add_body(doc, "This report intentionally does not repeat the prototype report's latency, throughput, or relevance percentages as final measurements. Those figures were associated with an earlier H2 single-node prototype and are not evidence for the current PostgreSQL, Redis, RabbitMQ, and shard configuration. A repeatable load test with a fixed corpus and environment would be required before reporting quantitative final performance.")
    heading(doc, "4.3 Design Decisions and Their Effect", 2)
    report_table(doc, ["Decision", "Effect"], [
        ["Synchronous index creation", "Avoids the user-visible delay in which a successfully uploaded file cannot yet be found."],
        ["Idempotent term creation", "Broker retries and startup repair do not create duplicate document-term records."],
        ["Shared PostgreSQL storage", "Simplifies persistence and recovery while allowing shards to filter logical partitions."],
        ["Coordinator fallback", "Keeps search available when shards are still starting, but is not a replacement for replicated indexes."],
        ["Hashing vector", "Avoids model download and external inference services, but does not provide genuine language-model semantics."],
    ], [5.2, 9.8])
    heading(doc, "4.4 Current Constraints", 2)
    bullet(doc, "Shards are separate application containers and query partitions, but they use a shared PostgreSQL database rather than independently replicated physical indexes.")
    bullet(doc, "Shard addressing is configured through Compose environment variables; there is no service discovery, health-aware routing, or automatic rebalancing.")
    bullet(doc, "The vector representation is deterministic hashing. It can complement lexical retrieval but is not a transformer or sentence-embedding model.")
    bullet(doc, "The ingestion pipeline accepts text-like files only and decodes them as UTF-8. PDF, DOCX, OCR, access control, and per-user namespaces are outside the present scope.")
    bullet(doc, "The current report records a functional end-to-end validation, not a formal benchmark or fault-injection study.")

    # Chapter 5
    doc.add_page_break()
    heading(doc, "Chapter 5 Conclusion and Future Work", 1)
    heading(doc, "5.1 Conclusion", 2)
    add_body(doc, "ShardSeek progressed from a persistent BM25 prototype to a containerized document-search system with PostgreSQL storage, Redis response caching, RabbitMQ indexing notifications, a coordinator, and four logical shards. The final system preserves the existing user interface while adding a complete ingestion, persistence, indexing, vector, hybrid ranking, and distributed query workflow. The immediate-search guarantee after upload is supported by synchronous, transactional index construction and idempotent event handling.")
    add_body(doc, "The implementation also demonstrates why implementation boundaries should be recorded precisely. The four shards are logical partitions backed by a shared database, and the stored vector is a signed hashing representation rather than a pretrained semantic embedding. These choices make the final build self-contained and practical for the project environment while identifying clear directions for a production-scale extension.")
    heading(doc, "5.2 Future Work", 2)
    report_table(doc, ["Area", "Next improvement"], [
        ["Semantic retrieval", "Replace signed hashing with a versioned sentence-embedding model and use a vector index suitable for similarity search."],
        ["Shard storage", "Move to physically independent shard indexes or databases with replication, rebalancing, and recovery procedures."],
        ["Routing", "Add service discovery, health checks, timeouts, and circuit breakers for robust coordinator routing."],
        ["Evaluation", "Run repeatable load, latency, cache-hit, relevance, and failure-recovery experiments with a fixed corpus."],
        ["Ingestion", "Add safe extractors for PDF and DOCX, explicit encoding detection, and content-size policies."],
        ["Security", "Add authentication, authorization, per-user namespaces, and audit logs before multi-user deployment."],
    ], [4.4, 10.6])
    heading(doc, "References", 1)
    add_reference(doc, "[1] S. Robertson and H. Zaragoza, The Probabilistic Relevance Framework: BM25 and Beyond, Foundations and Trends in Information Retrieval, 2009.")
    add_reference(doc, "[2] C. D. Manning, P. Raghavan, and H. Schutze, Introduction to Information Retrieval, Cambridge University Press, 2008.")
    add_reference(doc, "[3] Spring Team, Spring Boot Reference Documentation, Spring Boot 3.4.x.")
    add_reference(doc, "[4] PostgreSQL Global Development Group, PostgreSQL 16 Documentation.")
    add_reference(doc, "[5] Redis, Redis Documentation.")
    add_reference(doc, "[6] RabbitMQ, RabbitMQ Documentation.")

    # Appendix
    doc.add_page_break()
    heading(doc, "Appendix A API and Deployment Summary", 1)
    report_table(doc, ["Method and path", "Purpose", "Input"], [
        ["POST /api/documents", "Upload one or more text files.", "multipart files"],
        ["POST /api/documents/text", "Insert text directly.", "JSON title and content"],
        ["GET /api/search", "Return ranked Top-K result cards.", "q and optional limit"],
        ["GET /api/documents/{id}", "Return stored document content and metadata.", "document UUID"],
        ["GET /api/metrics", "Show current node role, shard count, and record counters.", "none"],
        ["GET /api/internal/search", "Internal per-shard search endpoint.", "q and optional limit"],
    ], [4.4, 6.8, 3.8])
    heading(doc, "Runtime Configuration", 2)
    add_body(doc, "The supplied compose.yaml starts PostgreSQL, Redis, RabbitMQ, one coordinator, and shard services 0 through 3. The coordinator publishes port 8080 to the host. All services use the shardseek database credentials from the Compose file. The final application configuration sets PostgreSQL as the datasource, configures Redis and RabbitMQ hosts through environment variables, uses four shards by default, sets the vector dimension to 256, assigns BM25 and vector weights of 0.72 and 0.28, and uses a 300-second cache TTL.")
    heading(doc, "Run Command", 2)
    p = paragraph(doc, "docker compose up --build", align=WD_ALIGN_PARAGRAPH.CENTER, space_after=6)
    for run in p.runs:
        style_run(run, 11, bold=True)
    add_body(doc, "After all containers are running, the coordinator is available at http://localhost:8080. The RabbitMQ management interface is exposed at http://localhost:15672 by the Compose configuration.")

    doc.core_properties.title = "ShardSeek Final Project Report"
    doc.core_properties.author = "Nityam Mantri, Hitesh, Agambir Singh"
    doc.core_properties.subject = "UCS503 Software Engineering Project"
    doc.save(DOCX)
    build_pdf()
    print(DOCX)
    print(PDF)


def build_pdf():
    """Create the submission PDF directly so it does not depend on a local Word installation."""
    styles = getSampleStyleSheet()
    body = ParagraphStyle("Body", parent=styles["BodyText"], fontName="Times-Roman", fontSize=10.5,
                          leading=15, spaceAfter=8, firstLineIndent=18, alignment=4)
    h1 = ParagraphStyle("H1", parent=styles["Heading1"], fontName="Times-Bold", fontSize=15,
                        leading=18, spaceBefore=12, spaceAfter=7, textColor=colors.black)
    h2 = ParagraphStyle("H2", parent=styles["Heading2"], fontName="Times-Bold", fontSize=12,
                        leading=15, spaceBefore=9, spaceAfter=5, textColor=colors.black)
    center = ParagraphStyle("Center", parent=body, alignment=TA_CENTER, firstLineIndent=0, spaceAfter=6)
    caption_style = ParagraphStyle("Caption", parent=center, fontName="Times-Italic", fontSize=8.5, leading=11)
    code = ParagraphStyle("Code", parent=center, fontName="Courier-Bold", fontSize=10, leading=13)
    story = []

    def p(text, style=body):
        story.append(RLParagraph(text, style))

    def ht(text, level=1):
        story.append(RLParagraph(text, h1 if level == 1 else h2))

    def table(headers, rows, widths):
        data = [[RLParagraph(str(x), ParagraphStyle("th", parent=body, fontName="Times-Bold", fontSize=8.2,
                                                     leading=10, textColor=colors.white, alignment=TA_CENTER)) for x in headers]]
        cell_style = ParagraphStyle("td", parent=body, fontSize=8.2, leading=10, firstLineIndent=0, spaceAfter=0)
        for row in rows:
            data.append([RLParagraph(str(x), cell_style) for x in row])
        tbl = RLTable(data, colWidths=[w * cm for w in widths], repeatRows=1, hAlign="CENTER")
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#18324B")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D9D9D9")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5F8FB")]),
        ]))
        story.append(tbl)
        story.append(Spacer(1, 8))

    def bullet_pdf(text):
        p("• " + text, ParagraphStyle("Bullet", parent=body, firstLineIndent=0, leftIndent=15, spaceAfter=4))

    logo = ROOT / "assets" / "tiet-logo.png"
    if logo.exists():
        img = RLImage(str(logo), width=3.0 * cm, height=3.0 * cm)
        img.hAlign = "CENTER"
        story.extend([Spacer(1, 24), img, Spacer(1, 13)])
    p("UCS503 Software Engineering Project", center)
    p("ShardSeek Final Project Report", ParagraphStyle("CoverTitle", parent=center, fontName="Times-Bold", fontSize=22, leading=28, spaceAfter=11))
    p("Distributed Document Search with Hybrid Ranking", ParagraphStyle("CoverSub", parent=center, fontName="Times-Roman", fontSize=14, leading=18, spaceAfter=24))
    p("Final implementation report", ParagraphStyle("CoverIt", parent=center, fontName="Times-Italic", fontSize=13, spaceAfter=25))
    for line, bold in [
        ("Submitted by", True), ("1024240002  Nityam Mantri", False), ("1024240021  Hitesh", False),
        ("1024240032  Agambir Singh", False), ("", False), ("Submitted to", True),
        ("Dr. Jeelani Asif", False), ("", False),
        ("Department of Computer Science and Engineering", False),
        ("Thapar Institute of Engineering and Technology, Patiala", False), ("Academic Year 2026-2027", False),
    ]:
        p(line or "&nbsp;", ParagraphStyle("CoverLine" + line, parent=center, fontName="Times-Bold" if bold else "Times-Roman", fontSize=11.5, spaceAfter=4))
    story.append(PageBreak())

    ht("Abstract")
    p("ShardSeek is a document search system implemented in Java and Spring Boot. It accepts UTF-8 text documents through a browser interface or REST API, normalizes and tokenizes the content, persists the document and its term statistics in PostgreSQL, and returns ranked results through a hybrid ranking pipeline. The final implementation extends the earlier single-node prototype with a coordinator and four logical shard services, Redis-backed response caching, RabbitMQ indexing events, PostgreSQL persistence, and a deterministic vector representation that supplements BM25 keyword scoring.")
    p("The coordinator assigns each document to one of four shard identifiers, indexes it synchronously so that it is immediately searchable, publishes an idempotent indexing event, and fans out a query to the shard services. Each shard filters its logical partition and returns candidate results; the coordinator merges duplicate-free results and applies the requested Top-K limit. The report records the implemented architecture, data model, ranking design, observable end-to-end behaviour, and the remaining boundaries of the current build. It does not claim a pretrained neural embedding model, separate physical storage per shard, or performance measurements that were not reproduced for this final version.")
    ht("Report Outline")
    table(["Section", "Contents"], [["Chapter 1", "Introduction, problem statement, objectives, and scope"], ["Chapter 2", "Final system design, architecture, data model, and interfaces"], ["Chapter 3", "Implementation of ingestion, indexing, ranking, shards, cache, and messaging"], ["Chapter 4", "Completed work, functional validation, observations, and constraints"], ["Chapter 5", "Conclusion and future work"], ["Appendix", "API summary and deployment configuration"]], [3.0, 12.0])
    story.append(PageBreak())

    ht("Chapter 1 Introduction")
    ht("1.1 Background and Problem Statement", 2)
    p("Search is a fundamental capability for systems that collect reports, notes, logs, and other textual records. A basic database substring query cannot provide term-frequency weighting, length normalization, result snippets, or ranked multi-term retrieval. A single service can also become a bottleneck when the collection or query volume increases. ShardSeek was developed to make the indexing and ranking pipeline explicit while keeping it accessible through a small browser interface and REST API.")
    p("The project addresses four related needs: persistent storage of source documents and term statistics, efficient lexical retrieval, a mechanism for repeated-query caching, and an architecture that can divide the collection into logical search partitions. The final implementation uses PostgreSQL for durable records, Redis for response caching, RabbitMQ for indexing notifications, and four shard processes coordinated by a Spring Boot service.")
    ht("1.2 Final Objectives", 2)
    table(["Objective", "Final status", "Implemented evidence"], [["Ingest text documents", "Completed", "Multipart and JSON endpoints accept text, create document records, and return indexed metadata."], ["Build persistent inverted index", "Completed", "One document_terms row is stored for each distinct normalized term with its frequency."], ["Rank keyword results", "Completed", "BM25 with k1=1.5 and b=0.75 produces ordered Top-K results and matched-term snippets."], ["Add vector signal", "Completed with scope limit", "A 256-dimensional signed hashing representation is stored and cosine similarity contributes to ranking."], ["Run four shards", "Completed as logical partitions", "Coordinator, shard-0, shard-1, shard-2, and shard-3 are defined in Compose and queried concurrently."], ["Cache and event notification", "Completed", "Redis TTL cache is invalidated on ingestion; RabbitMQ distributes idempotent indexing events."]], [4.5, 3.1, 7.4])
    ht("1.3 Scope", 2)
    p("The supported ingestion path treats files as UTF-8 text. The browser interface accepts .txt, .md, .csv, .json, .html, .htm, .xml, and .log files. It does not parse binary formats such as PDF, DOCX, scanned images, or arbitrary media. The project is therefore a full-text document search implementation, not a general document-extraction service.")
    story.append(PageBreak())

    ht("Chapter 2 Final System Design")
    ht("2.1 Implemented Architecture", 2)
    p("The final deployment contains one coordinator service and four shard services running the same Spring Boot application with different role and shard identifier settings. The coordinator exposes the user-facing API on port 8080. For a search request, it issues concurrent internal HTTP requests to each shard and merges the returned candidates by document identifier before retaining the highest scoring results. PostgreSQL is shared by these services and is filtered by shard_id during a shard search.")
    arch_img = RLImage(str(ARCH), width=16.0 * cm, height=8.53 * cm)
    arch_img.hAlign = "CENTER"
    story.append(arch_img)
    p("Figure 2.1 Implemented runtime architecture. The four services provide logical partitions over shared PostgreSQL storage.", caption_style)
    ht("2.2 Components and Responsibilities", 2)
    table(["Component", "Responsibility", "Implemented technology"], [["Browser UI", "Uploads files, sends queries, shows metrics and ranked result cards.", "Static HTML, CSS, and JavaScript served by Spring Boot"], ["SearchController", "Exposes document, search, document-view, metrics, and internal shard-search endpoints.", "Spring MVC REST controller"], ["DistributedSearchService", "Ingests documents, calculates scores, caches results, coordinates shard fan-out, and merges Top-K results.", "Java service with JPA, Redis, RabbitMQ, and HttpClient"], ["Shard services", "Run logical-partition searches using the service shard identifier.", "Four Compose services"], ["PostgreSQL", "Stores documents, token counts, shard IDs, serialized vectors, and term frequencies.", "PostgreSQL 16"], ["Redis", "Stores serialized search responses under a five-minute default TTL.", "Redis 7"], ["RabbitMQ", "Publishes document.indexed events to durable per-shard queues.", "RabbitMQ management image"]], [3.1, 7.6, 4.3])
    story.append(PageBreak())
    ht("2.3 Data Model", 2)
    p("The documents table stores a UUID identifier, original title, full content, media type, creation time, assigned shard_id, token count, and serialized embedding. The document_terms table stores the normalized term, its frequency in a document, and a copied shard_id. It enforces one row per document-term pair and indexes term with shard_id, which supports per-shard postings lookup. This model represents the persistent inverted index: a term lookup returns the postings needed for BM25 scoring.")
    table(["Table", "Relevant fields", "Purpose"], [["documents", "id, title, content, media_type, created_at, shard_id, token_count, embedding", "Durable source document and ranking metadata."], ["document_terms", "document_id, term, term_frequency, shard_id", "Posting records for lexical search and shard filtering."], ["Redis key space", "search:v2:&lt;normalized query&gt;:&lt;limit&gt;", "Cached serialized response with configurable TTL."], ["RabbitMQ queues", "shardseek.indexer.0 through shardseek.indexer.3", "Durable notifications for target shard indexing."]], [3.1, 6.0, 5.9])
    ht("2.4 Interfaces", 2)
    p("The public API provides POST /api/documents for multipart file upload, POST /api/documents/text for JSON text insertion, GET /api/search for ranked retrieval, GET /api/documents/{id} for a stored document, and GET /api/metrics for counters and role information. GET /api/internal/search is reserved for coordinator-to-shard requests. Search limits are constrained to one through fifty results.")
    story.append(PageBreak())

    ht("Chapter 3 Implementation")
    ht("3.1 Document Ingestion and Persistent Indexing", 2)
    p("For every uploaded file, the controller decodes the byte stream as UTF-8 and passes the title and content to the service layer. TextAnalyzer lowercases the text, extracts alphanumeric word tokens, and applies stop-word filtering. The service creates a UUID and maps it to a shard with floorMod(UUID.hashCode(), shardCount). It then persists the document, its token count, and its vector representation in PostgreSQL.")
    p("The service calculates a frequency map of distinct normalized terms and writes a document_terms record for each term. Index construction occurs in the same request transaction rather than being deferred to the message broker. A newly uploaded document is therefore searchable when the upload request completes. The broker event remains part of the design as an idempotent notification and retry path. On application startup, the coordinator also scans documents without term records and rebuilds any missing index entries.")
    ht("3.2 Lexical Retrieval with BM25", 2)
    p("The query is normalized by the same analyzer used during ingestion. For every unique query term, the service retrieves matching term-statistics records and calculates a BM25 contribution using k1 = 1.5 and b = 0.75. The calculation uses the term frequency, the document token count, the average candidate-document length, and inverse document frequency. Scores are summed per document. The response includes the title, a contextual snippet, matched terms, and final score.")
    p("BM25(d,q) = sum over query terms of IDF(t) x [ tf(t,d) x 2.5 / (tf(t,d) + 1.5 x (0.25 + 0.75 x |d| / avgdl)) ]", ParagraphStyle("Equation", parent=center, fontName="Times-Italic", fontSize=9.5, leading=12))
    ht("3.3 Vector Representation and Hybrid Ranking", 2)
    p("The final system stores a 256-dimensional vector for every document. The vector is produced by signed hashing: each normalized token is mapped to a dimension using its Java hash code, contributes either +1 or -1, and the completed vector is L2-normalized. A query is processed by the same function. Cosine similarity is calculated against stored document vectors, and candidates with a similarity below 0.12 are excluded from the vector candidate set.")
    p("The final score is 0.72 x BM25 score plus 0.28 x cosine similarity. This design gives exact lexical evidence the larger weight while allowing the vector signal to contribute another retrieval path. The representation is deterministic, local, and has no external model dependency. It should be understood as a compact hashing embedding rather than a pretrained language-model embedding: it does not reliably represent synonymy or broader semantic meaning.")
    ht("3.4 Logical Sharding and Query Coordination", 2)
    p("Compose defines one coordinator and four shards. When configured as coordinator, the service creates four CompletableFuture tasks and calls each shard's internal search endpoint. A shard receives the same query but restricts document and posting candidates to its configured shard_id. The coordinator deduplicates by document ID, retains the greater score if an identifier occurs twice, sorts the merged candidates, and applies the user limit. If no shard replies during startup, the coordinator has a local shared-index fallback so a transient startup race does not turn a valid search into an empty result.")
    story.append(PageBreak())
    ht("3.5 Cache and Message Queue", 2)
    p("Search responses are serialized in Redis with keys based on the normalized query and requested limit. The default expiration is 300 seconds. Document ingestion clears prior search keys so a fresh upload can be found immediately rather than waiting for cache expiration. RabbitMQ uses the shardseek.documents topic exchange and the document.indexed routing key. Each shard has a durable queue named for its shard number. The indexing worker checks that an event is intended for its own shard and the index-builder returns early if records already exist, making event handling safe to repeat.")
    ht("3.6 Browser Interface", 2)
    p("The original browser interface was preserved. It offers multi-file selection, a search input, visible latency and document counters, result cards, matched terms, snippets, and a document viewer. The user interface calls the REST API and does not implement ranking itself. This keeps the visible workflow stable while the backend changed from the early prototype's local setup to the final containerized runtime.")
    story.append(PageBreak())

    ht("Chapter 4 Results and Evaluation")
    ht("4.1 Completed Work", 2)
    p("The final build satisfies the core end-to-end workflow: upload a text document, persist its content and index records, create and store a vector representation, query through the coordinator, obtain ranked results, and retrieve the complete document. The implementation also contains operational features that were future work in the prototype stage: PostgreSQL persistence, Redis cache integration, RabbitMQ indexing notifications, and Compose services for the coordinator plus four shards.")
    table(["Workflow step", "Observed final behaviour"], [["Upload", "A multipart text upload creates a UUID-backed document with an assigned shard identifier."], ["Index", "Term-frequency records are written synchronously, so an accepted upload is immediately searchable."], ["Vector", "A normalized 256-value signed-hash vector is encoded and stored with the document."], ["Search", "Exact normalized terms retrieve postings and generate BM25 candidates; vector candidates are also considered."], ["Distribution", "The coordinator calls all configured shard endpoints concurrently and merges results."], ["Document access", "A ranked result can be followed by GET /api/documents/{id} to obtain its stored content."]], [4.2, 10.8])
    ht("4.2 Functional Validation", 2)
    p("A final end-to-end check used a newly inserted text document containing a distinctive exact token. The upload endpoint accepted the document, PostgreSQL held a non-empty stored vector and the document's term records, and a search for that token returned the document as a result. The subsequent document endpoint returned the same stored content. This check confirms the complete ingest-store-index-search-retrieve path for the current final build.")
    p("This report intentionally does not repeat the prototype report's latency, throughput, or relevance percentages as final measurements. Those figures were associated with an earlier H2 single-node prototype and are not evidence for the current PostgreSQL, Redis, RabbitMQ, and shard configuration. A repeatable load test with a fixed corpus and environment would be required before reporting quantitative final performance.")
    ht("4.3 Design Decisions and Their Effect", 2)
    table(["Decision", "Effect"], [["Synchronous index creation", "Avoids the user-visible delay in which a successfully uploaded file cannot yet be found."], ["Idempotent term creation", "Broker retries and startup repair do not create duplicate document-term records."], ["Shared PostgreSQL storage", "Simplifies persistence and recovery while allowing shards to filter logical partitions."], ["Coordinator fallback", "Keeps search available when shards are still starting, but is not a replacement for replicated indexes."], ["Hashing vector", "Avoids model download and external inference services, but does not provide genuine language-model semantics."]], [5.2, 9.8])
    ht("4.4 Current Constraints", 2)
    bullet_pdf("Shards are separate application containers and query partitions, but they use a shared PostgreSQL database rather than independently replicated physical indexes.")
    bullet_pdf("Shard addressing is configured through Compose environment variables; there is no service discovery, health-aware routing, or automatic rebalancing.")
    bullet_pdf("The vector representation is deterministic hashing. It can complement lexical retrieval but is not a transformer or sentence-embedding model.")
    bullet_pdf("The ingestion pipeline accepts text-like files only and decodes them as UTF-8. PDF, DOCX, OCR, access control, and per-user namespaces are outside the present scope.")
    bullet_pdf("The current report records a functional end-to-end validation, not a formal benchmark or fault-injection study.")

    ht("Chapter 5 Conclusion and Future Work")
    ht("5.1 Conclusion", 2)
    p("ShardSeek progressed from a persistent BM25 prototype to a containerized document-search system with PostgreSQL storage, Redis response caching, RabbitMQ indexing notifications, a coordinator, and four logical shards. The final system preserves the existing user interface while adding a complete ingestion, persistence, indexing, vector, hybrid ranking, and distributed query workflow. The immediate-search guarantee after upload is supported by synchronous, transactional index construction and idempotent event handling.")
    p("The implementation also demonstrates why implementation boundaries should be recorded precisely. The four shards are logical partitions backed by a shared database, and the stored vector is a signed hashing representation rather than a pretrained semantic embedding. These choices make the final build self-contained and practical for the project environment while identifying clear directions for a production-scale extension.")
    ht("5.2 Future Work", 2)
    table(["Area", "Next improvement"], [["Semantic retrieval", "Replace signed hashing with a versioned sentence-embedding model and use a vector index suitable for similarity search."], ["Shard storage", "Move to physically independent shard indexes or databases with replication, rebalancing, and recovery procedures."], ["Routing", "Add service discovery, health checks, timeouts, and circuit breakers for robust coordinator routing."], ["Evaluation", "Run repeatable load, latency, cache-hit, relevance, and failure-recovery experiments with a fixed corpus."], ["Ingestion", "Add safe extractors for PDF and DOCX, explicit encoding detection, and content-size policies."], ["Security", "Add authentication, authorization, per-user namespaces, and audit logs before multi-user deployment."]], [4.4, 10.6])
    story.append(PageBreak())
    ht("References")
    for reference in ["[1] S. Robertson and H. Zaragoza, The Probabilistic Relevance Framework: BM25 and Beyond, Foundations and Trends in Information Retrieval, 2009.", "[2] C. D. Manning, P. Raghavan, and H. Schutze, Introduction to Information Retrieval, Cambridge University Press, 2008.", "[3] Spring Team, Spring Boot Reference Documentation, Spring Boot 3.4.x.", "[4] PostgreSQL Global Development Group, PostgreSQL 16 Documentation.", "[5] Redis, Redis Documentation.", "[6] RabbitMQ, RabbitMQ Documentation."]:
        p(reference, ParagraphStyle("Ref", parent=body, fontSize=9.5, leading=12, firstLineIndent=-14, leftIndent=14, spaceAfter=4))
    story.append(PageBreak())

    ht("Appendix A API and Deployment Summary")
    table(["Method and path", "Purpose", "Input"], [["POST /api/documents", "Upload one or more text files.", "multipart files"], ["POST /api/documents/text", "Insert text directly.", "JSON title and content"], ["GET /api/search", "Return ranked Top-K result cards.", "q and optional limit"], ["GET /api/documents/{id}", "Return stored document content and metadata.", "document UUID"], ["GET /api/metrics", "Show current node role, shard count, and record counters.", "none"], ["GET /api/internal/search", "Internal per-shard search endpoint.", "q and optional limit"]], [4.4, 6.8, 3.8])
    ht("Runtime Configuration", 2)
    p("The supplied compose.yaml starts PostgreSQL, Redis, RabbitMQ, one coordinator, and shard services 0 through 3. The coordinator publishes port 8080 to the host. All services use the shardseek database credentials from the Compose file. The final application configuration sets PostgreSQL as the datasource, configures Redis and RabbitMQ hosts through environment variables, uses four shards by default, sets the vector dimension to 256, assigns BM25 and vector weights of 0.72 and 0.28, and uses a 300-second cache TTL.")
    ht("Run Command", 2)
    p("docker compose up --build", code)
    p("After all containers are running, the coordinator is available at http://localhost:8080. The RabbitMQ management interface is exposed at http://localhost:15672 by the Compose configuration.")

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Times-Roman", 8.5)
        canvas.drawRightString(A4[0] - 2.5 * cm, 0.65 * cm, f"Page {doc.page}")
        canvas.restoreState()

    pdf = SimpleDocTemplate(str(PDF), pagesize=A4, rightMargin=2.5 * cm, leftMargin=2.5 * cm,
                            topMargin=2.3 * cm, bottomMargin=1.8 * cm, title="ShardSeek Final Project Report",
                            author="Nityam Mantri, Hitesh, Agambir Singh")
    pdf.build(story, onFirstPage=footer, onLaterPages=footer)


if __name__ == "__main__":
    build()
