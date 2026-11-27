import asyncio
import time
from pathlib import Path

import fitz
from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import storage, limits
from .config import (ALLOWED_EXTENSIONS, CHROME_BIN, LIBREOFFICE_BIN,
                     MAX_UPLOAD_MB, PANDOC_BIN, PROCESSED_DIR, TESSERACT_BIN,
                     TESSDATA_PREFIX)
from .registry import targets_for, REGISTRY, PREVIEW_ONLY
from .services import ai as ai_svc
from .services import convert as conv
from .services import ocr as ocr_svc
from .services import pdftools

app = FastAPI(title="OmniFile AI", version="1.0.0")

# --- simple in-memory rate limiting (60 req/min per IP) ---
_hits: dict = {}
WINDOW = 60.0
LIMIT = 120


@app.middleware("http")
async def rate_limit(request: Request, call_next):
    ip = request.client.host if request.client else "?"
    now = time.time()
    bucket = [t for t in _hits.get(ip, []) if now - t < WINDOW]
    if len(bucket) >= LIMIT:
        return JSONResponse({"detail": "Rate limit exceeded. Try again shortly."}, 429)
    bucket.append(now)
    _hits[ip] = bucket
    return await call_next(request)


@app.on_event("startup")
async def startup():
    storage.cleanup_old()


# ---------- helpers ----------

MAGIC = {
    b"%PDF": "pdf", b"\x89PNG": "png", b"\xff\xd8\xff": "jpg",
    b"GIF8": "gif", b"BM": "bmp", b"PK\x03\x04": "zip",
    b"RIFF": "webp",
}


def sniff(path: Path) -> str:
    try:
        head = path.read_bytes()[:16]
    except Exception:
        return ""
    for sig, kind in MAGIC.items():
        if head.startswith(sig):
            return kind
    return "text" if b"\x00" not in head[:512] else "bin"


def must_file(rid: str):
    rec = storage.get(rid)
    if not rec:
        raise HTTPException(404, "File not found.")
    p = storage.path_for(rec)
    if not p.exists():
        raise HTTPException(410, "File was cleaned up. Upload it again.")
    return rec, p


def register_output(src_rec, out: Path, action: str, detail: str = ""):
    ext = out.suffix.lstrip(".").lower()
    name = f"{Path(src_rec['name']).stem}-{action}.{ext}" if src_rec else out.name
    rec, dest = storage.new_record(name, ext, out.stat().st_size, "processed",
                                   source_id=src_rec["id"] if src_rec else None,
                                   extra={"action": action})
    out.replace(dest)
    storage.add_history(action, src_rec["name"] if src_rec else "-", name, detail)
    return rec


def pages_text(rec, path: Path):
    """Per-page text for AI endpoints."""
    e = rec["ext"]
    if e == "pdf":
        doc = fitz.open(path)
        pages = [{"page": i + 1, "text": p.get_text()} for i, p in enumerate(doc)]
        doc.close()
        return pages
    if e in ("txt", "md", "csv", "json", "xml", "html"):
        return [{"page": 1, "text": path.read_text(encoding="utf-8", errors="replace")[:200000]}]
    if e == "docx":
        import docx
        d = docx.Document(str(path))
        return [{"page": 1, "text": "\n".join(p.text for p in d.paragraphs)}]
    raise HTTPException(400, f"AI tools cannot read .{e} files yet (try converting to PDF or TXT first).")


# ---------- health / meta ----------

@app.get("/api/health")
def health():
    import shutil
    def ok(b):
        return shutil.which(b) is not None or Path(b).exists()
    return {
        "status": "ok",
        "engines": {"libreoffice": ok(LIBREOFFICE_BIN), "tesseract": ok(TESSERACT_BIN),
                    "pandoc": ok(PANDOC_BIN), "chromium": ok(CHROME_BIN)},
        "ocr_langs": ["eng", "ara"],
        "ai_provider_configured": ai_svc.ai_configured(),
        "max_upload_mb": MAX_UPLOAD_MB,
    }


@app.get("/api/conversions/{ext}")
def conversions(ext: str):
    ext = ext.lower().lstrip(".")
    if ext in PREVIEW_ONLY:
        return {"ext": ext, "targets": [], "note": "Preview only - no conversions implemented for this format."}
    return {"ext": ext, "targets": targets_for(ext)}


@app.get("/api/registry")
def full_registry():
    return {"registry": REGISTRY, "preview_only": sorted(PREVIEW_ONLY)}


# ---------- upload / files ----------

@app.post("/api/upload")
async def upload(files: list[UploadFile] = File(...)):
    results = []
    for f in files:
        name = f.filename or "file"
        ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
        if ext not in ALLOWED_EXTENSIONS:
            results.append({"name": name, "ok": False, "error": f".{ext} files are not supported."})
            continue
        data = await f.read()
        if len(data) == 0:
            results.append({"name": name, "ok": False, "error": "Empty file."})
            continue
        max_bytes = MAX_UPLOAD_MB * 1024 * 1024
        if len(data) > max_bytes:
            results.append({"name": name, "ok": False,
                            "error": f"Too large ({len(data)//1048576} MB). Limit is {MAX_UPLOAD_MB} MB."})
            continue
        rec, dest = storage.new_record(name, ext, len(data), "upload")
        dest.write_bytes(data)
        kind = sniff(dest)
        expected_bin = {"pdf", "zip"} | {"png", "jpg", "gif", "bmp", "webp"}
        if ext in ("docx", "xlsx", "pptx", "odt", "ods", "odp", "epub") and kind != "zip":
            storage.delete(rec["id"])
            results.append({"name": name, "ok": False, "error": "File content does not match its extension."})
            continue
        if ext == "pdf" and kind != "pdf":
            storage.delete(rec["id"])
            results.append({"name": name, "ok": False, "error": "File content is not a real PDF."})
            continue
        storage.add_history("upload", name, name)
        results.append({"name": name, "ok": True, "file": rec,
                        "suggested": [t["target"] for t in targets_for(ext)]})
    return {"results": results}


@app.get("/api/files")
def files():
    return {"files": storage.list_files()}


@app.get("/api/files/{rid}")
def file_detail(rid: str):
    rec, _ = must_file(rid)
    return {"file": rec, "conversions": targets_for(rec["ext"])}


class Rename(BaseModel):
    name: str


@app.patch("/api/files/{rid}")
def file_rename(rid: str, body: Rename):
    rec = storage.rename(rid, body.name)
    if not rec:
        raise HTTPException(404, "File not found.")
    return {"file": rec}


@app.delete("/api/files/{rid}")
def file_delete(rid: str):
    if not storage.delete(rid):
        raise HTTPException(404, "File not found.")
    return {"deleted": True}


@app.get("/api/files/{rid}/download")
def download(rid: str):
    rec, p = must_file(rid)
    return FileResponse(p, filename=rec["name"])


@app.get("/api/files/{rid}/preview")
def preview(rid: str):
    rec, p = must_file(rid)
    if rec["ext"] == "pdf":
        return FileResponse(p, media_type="application/pdf")
    if rec["ext"] in ("jpg", "jpeg", "png", "webp", "bmp", "gif"):
        return FileResponse(p)
    if rec["ext"] in ("txt", "md", "csv", "json", "xml", "html"):
        return {"kind": "text", "text": p.read_text(encoding="utf-8", errors="replace")[:200000]}
    if rec["ext"] == "docx":
        import docx
        d = docx.Document(str(p))
        return {"kind": "text", "text": "\n".join(par.text for par in d.paragraphs),
                "note": "Text preview only; download for full formatting."}
    raise HTTPException(400, f"No preview for .{rec['ext']}.")


# ---------- conversion ----------

class ConvertReq(BaseModel):
    file_id: str
    target: str


@app.post("/api/convert")
def convert(req: ConvertReq):
    limits.check()
    rec, p = must_file(req.file_id)
    target = req.target.lower().lstrip(".")
    if target not in [t["target"] for t in targets_for(rec["ext"])]:
        raise HTTPException(400, f"{rec['ext']} -> {target} is not supported.")
    try:
        out = conv.convert(p, rec["ext"], target)
    except conv.ConversionError as e:
        raise HTTPException(422, str(e))
    return {"ok": True, "file": register_output(rec, out, f"to-{target}")}


# ---------- PDF tools ----------

class MergeReq(BaseModel):
    file_ids: list[str]


@app.post("/api/pdf/merge")
def pdf_merge(req: MergeReq):
    limits.check()
    if len(req.file_ids) < 2:
        raise HTTPException(400, "Select at least two PDFs.")
    paths = []
    recs = []
    for fid in req.file_ids:
        rec, p = must_file(fid)
        if rec["ext"] != "pdf":
            raise HTTPException(400, f"{rec['name']} is not a PDF.")
        paths.append(p)
        recs.append(rec)
    out = PROCESSED_DIR / "merged.pdf"
    try:
        pdftools.merge(paths, out)
    except pdftools.PdfError as e:
        raise HTTPException(422, str(e))
    return {"ok": True, "file": register_output(recs[0], out, "merged",
                                                f"{len(recs)} files")}


class PdfReq(BaseModel):
    file_id: str
    pages: str = "all"
    angle: int = 90
    order: str = ""
    text: str = ""
    password: str = ""


import secrets as _sec

def _tmp_out(p: Path, suffix: str = ".pdf") -> Path:
    return PROCESSED_DIR / f"{p.stem}_{_sec.token_hex(4)}{suffix}"


def _pdf_op(fid, action, fn):
    limits.check()
    rec, p = must_file(fid)
    if rec["ext"] != "pdf":
        raise HTTPException(400, "Not a PDF.")
    out = _tmp_out(p)
    try:
        fn(p, out)
    except pdftools.PdfError as e:
        raise HTTPException(422, str(e))
    except Exception as e:
        raise HTTPException(422, f"{action} failed: {e}")
    return {"ok": True, "file": register_output(rec, out, action)}


@app.post("/api/pdf/split")
def pdf_split(req: PdfReq):
    limits.check()
    rec, p = must_file(req.file_id)
    out = _tmp_out(p)
    try:
        out = pdftools.split(p, req.pages.replace(",", "-") if ";" not in req.pages else req.pages, out)
    except pdftools.PdfError as e:
        raise HTTPException(422, str(e))
    return {"ok": True, "file": register_output(rec, out, "split", req.pages)}


@app.post("/api/pdf/rotate")
def pdf_rotate(req: PdfReq):
    return _pdf_op(req.file_id, "rotated", lambda p, o: pdftools.rotate(p, req.pages, req.angle, o))


@app.post("/api/pdf/delete-pages")
def pdf_delete(req: PdfReq):
    return _pdf_op(req.file_id, "pages-deleted", lambda p, o: pdftools.delete_pages(p, req.pages, o))


@app.post("/api/pdf/reorder")
def pdf_reorder(req: PdfReq):
    return _pdf_op(req.file_id, "reordered", lambda p, o: pdftools.reorder(p, req.order, o))


@app.post("/api/pdf/extract-pages")
def pdf_extract_pages(req: PdfReq):
    return _pdf_op(req.file_id, "extracted", lambda p, o: pdftools.extract_pages(p, req.pages, o))


@app.post("/api/pdf/compress")
def pdf_compress(req: PdfReq):
    rec, p = must_file(req.file_id)
    before = p.stat().st_size
    r = _pdf_op(req.file_id, "compressed", lambda p2, o: pdftools.compress(p2, o))
    after_rec = storage.get(r["file"]["id"])
    after = storage.path_for(after_rec).stat().st_size
    r["saved_pct"] = round(100 * (1 - after / before), 1) if before else 0
    return r


@app.post("/api/pdf/page-numbers")
def pdf_page_numbers(req: PdfReq):
    return _pdf_op(req.file_id, "numbered", pdftools.add_page_numbers)


@app.post("/api/pdf/watermark")
def pdf_watermark(req: PdfReq):
    if not req.text.strip():
        raise HTTPException(400, "Watermark text is required.")
    return _pdf_op(req.file_id, "watermarked", lambda p, o: pdftools.watermark(p, req.text, o))


@app.post("/api/pdf/protect")
def pdf_protect(req: PdfReq):
    if len(req.password) < 4:
        raise HTTPException(400, "Password must be at least 4 characters.")
    return _pdf_op(req.file_id, "protected", lambda p, o: pdftools.protect(p, req.password, o))


@app.post("/api/pdf/unlock")
def pdf_unlock(req: PdfReq):
    if not req.password:
        raise HTTPException(400, "Supply the PDF password.")
    return _pdf_op(req.file_id, "unlocked", lambda p, o: pdftools.unlock(p, req.password, o))


@app.post("/api/pdf/extract-images")
def pdf_extract_images(req: PdfReq):
    rec, p = must_file(req.file_id)
    out = _tmp_out(p, ".zip")
    try:
        n = pdftools.extract_images(p, out)
    except pdftools.PdfError as e:
        raise HTTPException(422, str(e))
    return {"ok": True, "count": n, "file": register_output(rec, out, "images")}


@app.post("/api/pdf/extract-text")
def pdf_extract_text(req: PdfReq):
    rec, p = must_file(req.file_id)
    try:
        text = pdftools.extract_text(p)
    except pdftools.PdfError as e:
        raise HTTPException(422, str(e))
    if not text.strip():
        raise HTTPException(422, "No extractable text. This looks like a scanned PDF - use OCR.")
    out = _tmp_out(p, ".txt")
    out.write_text(text, encoding="utf-8")
    return {"ok": True, "chars": len(text), "file": register_output(rec, out, "text"),
            "sample": text[:2000]}


@app.get("/api/pdf/metadata/{rid}")
def pdf_metadata(rid: str):
    rec, p = must_file(rid)
    if rec["ext"] != "pdf":
        raise HTTPException(400, "Not a PDF.")
    return {"metadata": pdftools.metadata(p)}


@app.get("/api/pdf/thumbnails/{rid}")
def pdf_thumbs(rid: str):
    rec, p = must_file(rid)
    if rec["ext"] != "pdf":
        raise HTTPException(400, "Not a PDF.")
    names = pdftools.thumbnails(p, PROCESSED_DIR, rid)
    return {"pages": len(names), "thumbnails": [f"/api/thumb/{n}" for n in names]}


@app.get("/api/thumb/{name}")
def thumb(name: str):
    p = (PROCESSED_DIR / name).resolve()
    if PROCESSED_DIR.resolve() not in p.parents or not p.exists():
        raise HTTPException(404)
    return FileResponse(p, media_type="image/png")


# ---------- OCR ----------

class OcrReq(BaseModel):
    file_id: str
    lang: str = "eng+ara"


@app.post("/api/ocr")
def ocr(req: OcrReq):
    limits.check()
    rec, p = must_file(req.file_id)
    lang = req.lang if req.lang in ("eng", "ara", "eng+ara") else "eng+ara"
    try:
        if rec["ext"] == "pdf":
            pages = ocr_svc.ocr_pdf(p, lang)
        elif rec["ext"] in ("jpg", "jpeg", "png", "bmp", "tiff", "webp"):
            pages = [{"page": 1, "text": ocr_svc.ocr_image(p, lang)}]
        else:
            raise HTTPException(400, f"OCR supports PDF and images, not .{rec['ext']}.")
    except ocr_svc.OcrError as e:
        raise HTTPException(422, str(e))
    text = "\n\n".join(f"--- Page {pg['page']} ---\n{pg['text']}" for pg in pages)
    out = _tmp_out(p, ".txt")
    out.write_text(text, encoding="utf-8")
    frec = register_output(rec, out, "ocr", lang)
    return {"ok": True, "pages": len(pages), "chars": len(text),
            "file": frec, "text": text[:4000]}


# ---------- AI assistant ----------

class SummaryReq(BaseModel):
    file_id: str
    length: str = "medium"


@app.post("/api/ai/summarize")
def summarize(req: SummaryReq):
    rec, p = must_file(req.file_id)
    pages = pages_text(rec, p)
    text = "\n".join(pg["text"] for pg in pages)
    return ai_svc.summarize(text, req.length)


class AskReq(BaseModel):
    file_id: str
    question: str


@app.post("/api/ai/ask")
def ask(req: AskReq):
    rec, p = must_file(req.file_id)
    pages = pages_text(rec, p)
    return ai_svc.answer("\n".join(pg["text"] for pg in pages), pages, req.question)


class TranslateReq(BaseModel):
    file_id: str
    source: str = "auto"
    target: str = "en"


@app.post("/api/ai/translate")
def translate(req: TranslateReq):
    rec, p = must_file(req.file_id)
    pages = pages_text(rec, p)
    text = "\n".join(pg["text"] for pg in pages)[:8000]
    r = ai_svc.translate(text, req.source, req.target)
    if not r.get("ok"):
        raise HTTPException(503, r["error"])
    return r




# ---------- Office editor (DOCX / XLSX / PPTX) ----------
from .services import office as office_svc


@app.get("/api/office/structure/{rid}")
def office_structure(rid: str):
    rec, p = must_file(rid)
    try:
        if rec["ext"] == "docx":
            return {"format": "docx", **office_svc.docx_structure(p)}
        if rec["ext"] == "xlsx":
            return {"format": "xlsx", **office_svc.xlsx_structure(p)}
        if rec["ext"] == "pptx":
            return {"format": "pptx", **office_svc.pptx_structure(p)}
    except office_svc.OfficeError as e:
        raise HTTPException(422, str(e))
    except Exception as e:
        raise HTTPException(422, f"Could not read this file: {e}")
    raise HTTPException(400, f"The editor supports DOCX, XLSX and PPTX, not .{rec['ext']}.")


class OfficeEditReq(BaseModel):
    file_id: str
    ops: list[dict]


@app.post("/api/office/edit")
def office_edit(req: OfficeEditReq):
    limits.check()
    rec, p = must_file(req.file_id)
    if not req.ops:
        raise HTTPException(400, "No edits supplied.")
    if len(req.ops) > 500:
        raise HTTPException(400, "Too many edits in one request (max 500).")
    out = _tmp_out(p, "." + rec["ext"])
    try:
        if rec["ext"] == "docx":
            office_svc.docx_edit(p, out, req.ops)
        elif rec["ext"] == "xlsx":
            office_svc.xlsx_edit(p, out, req.ops)
        elif rec["ext"] == "pptx":
            office_svc.pptx_edit(p, out, req.ops)
        else:
            raise HTTPException(400, f"The editor supports DOCX, XLSX and PPTX, not .{rec['ext']}.")
    except office_svc.OfficeError as e:
        raise HTTPException(422, str(e))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(422, f"Edit failed: {e}")
    return {"ok": True, "file": register_output(rec, out, "edited"),
            "note": "Saved as a new copy; the original file is unchanged."}


@app.get("/api/office/styles")
def office_styles():
    return {"paragraph_styles": ["Normal", "Title", "Heading 1", "Heading 2", "Heading 3", "Quote"]}



class AnnotateReq(BaseModel):
    file_id: str
    page: int = 1
    text: str


@app.post("/api/pdf/highlight")
def pdf_highlight(req: PdfReq):
    if not req.text.strip():
        raise HTTPException(400, "Text to highlight is required.")
    limits.check()
    rec, p = must_file(req.file_id)
    out = _tmp_out(p)
    try:
        hits = pdftools.highlight_text(p, req.text, out)
    except pdftools.PdfError as e:
        raise HTTPException(422, str(e))
    return {"ok": True, "hits": hits, "file": register_output(rec, out, "highlighted")}


@app.post("/api/pdf/annotate")
def pdf_annotate(req: AnnotateReq):
    if not req.text.strip():
        raise HTTPException(400, "Annotation text is required.")
    limits.check()
    rec, p = must_file(req.file_id)
    out = _tmp_out(p)
    try:
        pdftools.add_annotation(p, req.page, req.text, out)
    except pdftools.PdfError as e:
        raise HTTPException(422, str(e))
    return {"ok": True, "file": register_output(rec, out, "annotated")}


class AddImageReq(BaseModel):
    file_id: str
    image_id: str
    page: int = 1


@app.post("/api/pdf/add-image")
def pdf_add_image(req: AddImageReq):
    limits.check()
    rec, p = must_file(req.file_id)
    irec, ipath = must_file(req.image_id)
    if irec["ext"] not in ("png", "jpg", "jpeg"):
        raise HTTPException(400, "Image must be PNG or JPG.")
    out = _tmp_out(p)
    try:
        pdftools.add_image(p, req.page, ipath, out)
    except pdftools.PdfError as e:
        raise HTTPException(422, str(e))
    return {"ok": True, "file": register_output(rec, out, "image-added")}


@app.get("/api/usage")
def usage():
    return limits.status()


# ---------- history / stats ----------

@app.get("/api/history")
def hist():
    return {"history": storage.history()}


@app.get("/api/stats")
def stats():
    files = storage.list_files()
    up = [f for f in files if f["kind"] == "upload"]
    pr = [f for f in files if f["kind"] == "processed"]
    return {"uploads": len(up), "processed": len(pr),
            "bytes": sum(f["size"] for f in files),
            "actions": len(storage.history())}


# ---------- frontend (built Vite app) ----------
FRONTEND = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if FRONTEND.exists():
    app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="spa")
