"""Conversion engine dispatch. Every function raises RuntimeError with a clear
message on failure; nothing reports success without a real output file."""
import csv
import html as html_mod
import subprocess
import tempfile
import threading
import zipfile
from pathlib import Path

# Serialize memory-heavy engines (LibreOffice, Chromium) so concurrent jobs
# cannot exhaust RAM on small hosts (e.g. 0.5 GB free tiers).
HEAVY_LOCK = threading.Lock()

import fitz  # PyMuPDF
from PIL import Image

from ..config import LIBREOFFICE_BIN, CHROME_BIN, PANDOC_BIN, PROCESSED_DIR

Image.MAX_IMAGE_PIXELS = 200_000_000


class ConversionError(RuntimeError):
    pass


def _run(cmd, timeout=180):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise ConversionError("Conversion timed out.")
    if p.returncode != 0:
        raise ConversionError(f"Engine error: {(p.stderr or p.stdout)[:300]}")
    return p


def _libreoffice(src: Path, target: str, out_dir: Path) -> Path:
    with HEAVY_LOCK:
        _run([LIBREOFFICE_BIN, "--headless", "--convert-to", target,
              "--outdir", str(out_dir), str(src)], timeout=300)
    out = out_dir / (src.stem + "." + target)
    if not out.exists() or out.stat().st_size == 0:
        raise ConversionError("LibreOffice produced no output.")
    return out


def _chrome_pdf(html_path: Path, out: Path):
    with HEAVY_LOCK:
        _run([CHROME_BIN, "--headless=new", "--disable-gpu", "--no-sandbox",
              "--disable-dev-shm-usage", "--no-pdf-header-footer",
              f"--print-to-pdf={out}", html_path.resolve().as_uri()], timeout=120)
    if not out.exists() or out.stat().st_size == 0:
        raise ConversionError("PDF rendering produced no output.")


def _text_to_pdf(src: Path, out: Path):
    text = src.read_text(encoding="utf-8", errors="replace")
    page = ("<!doctype html><meta charset='utf-8'><style>body{font-family:sans-serif;"
            "white-space:pre-wrap;direction:auto;unicode-bidi:plaintext;padding:2em}</style>"
            f"<body>{html_mod.escape(text)}")
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(page)
        tmp = Path(f.name)
    try:
        _chrome_pdf(tmp, out)
    finally:
        tmp.unlink(missing_ok=True)


def pdf_to_docx(src: Path, out: Path):
    from pdf2docx import Converter
    cv = Converter(str(src))
    try:
        cv.convert(str(out))
    finally:
        cv.close()
    if not out.exists() or out.stat().st_size == 0:
        raise ConversionError("pdf2docx produced no output.")


def pdf_to_txt(src: Path, out: Path):
    doc = fitz.open(src)
    text = "\n\n".join(p.get_text() for p in doc)
    doc.close()
    if not text.strip():
        raise ConversionError("No extractable text (scanned PDF? try OCR).")
    out.write_text(text, encoding="utf-8")


def pdf_to_images(src: Path, out: Path, fmt: str):
    doc = fitz.open(src)
    if len(doc) == 1:
        pix = doc[0].get_pixmap(dpi=150)
        pix.save(out)
    else:
        with zipfile.ZipFile(out.with_suffix(".zip"), "w", zipfile.ZIP_DEFLATED) as z:
            for i, page in enumerate(doc):
                pix = page.get_pixmap(dpi=150)
                z.writestr(f"page-{i+1:03d}.{fmt}", pix.tobytes(fmt))
        out = out.with_suffix(".zip")
    doc.close()
    return out


def images_to_pdf(src: Path, out: Path):
    im = Image.open(src)
    if im.mode in ("RGBA", "P", "LA"):
        im = im.convert("RGB")
    im.save(out, "PDF")


def convert_image(src: Path, out: Path, target: str):
    im = Image.open(src)
    if target in ("jpg", "jpeg"):
        im = im.convert("RGB")
        im.save(out, "JPEG", quality=92)
    elif target == "png":
        im.save(out, "PNG")
    elif target == "webp":
        im.save(out, "WEBP", quality=90)
    elif target == "bmp":
        im.convert("RGB").save(out, "BMP")
    elif target == "tiff":
        im.save(out, "TIFF")
    else:
        raise ConversionError(f"Unsupported image target {target}")


def csv_to_xlsx(src: Path, out: Path):
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    with open(src, newline="", encoding="utf-8-sig", errors="replace") as f:
        for row in csv.reader(f):
            ws.append(row)
    wb.save(out)


def xlsx_to_csv(src: Path, out: Path):
    import openpyxl
    wb = openpyxl.load_workbook(src, data_only=True)
    ws = wb.worksheets[0]
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        for row in ws.iter_rows(values_only=True):
            w.writerow(["" if c is None else c for c in row])


def docx_to_txt(src: Path, out: Path):
    import docx
    d = docx.Document(str(src))
    out.write_text("\n".join(p.text for p in d.paragraphs), encoding="utf-8")


def _pandoc(src: Path, target: str, out: Path):
    _run([PANDOC_BIN, str(src), "-o", str(out)], timeout=180)
    if not out.exists() or out.stat().st_size == 0:
        raise ConversionError("pandoc produced no output.")


def convert(src: Path, src_ext: str, target: str, out_dir: Path = PROCESSED_DIR) -> Path:
    """Dispatch one conversion. Returns the output path (may be .zip)."""
    out = out_dir / f"{src.stem}.{target}"
    e, t = src_ext.lower(), target.lower()
    if e == "pdf" and t == "docx":
        pdf_to_docx(src, out)
    elif e == "pdf" and t == "txt":
        pdf_to_txt(src, out)
    elif e == "pdf" and t in ("png", "jpg"):
        out = pdf_to_images(src, out, t)
    elif e in ("jpg", "jpeg", "png", "webp", "bmp", "tiff", "gif") and t == "pdf":
        images_to_pdf(src, out)
    elif e in ("jpg", "jpeg", "png", "webp", "bmp", "tiff", "gif"):
        convert_image(src, out, t)
    elif e == "txt" and t == "pdf":
        _text_to_pdf(src, out)
    elif e == "csv" and t == "xlsx":
        csv_to_xlsx(src, out)
    elif e == "xlsx" and t == "csv":
        xlsx_to_csv(src, out)
    elif e == "docx" and t == "txt":
        docx_to_txt(src, out)
    elif e in ("md", "epub") and t == "pdf":
        tmp = out_dir / f"{src.stem}.tmp.html"
        _pandoc(src, "html", tmp)
        try:
            _chrome_pdf(tmp, out)
        finally:
            tmp.unlink(missing_ok=True)
    elif e in ("md", "epub") and t == "html":
        _pandoc(src, "html", out)
    elif t in ("html", "docx") and e in ("md", "html", "docx") and e != t:
        _pandoc(src, t, out)
    else:
        # LibreOffice covers office formats
        lo_ok = {
            ("docx", "pdf"), ("doc", "pdf"), ("doc", "docx"), ("odt", "pdf"),
            ("odt", "docx"), ("rtf", "pdf"), ("rtf", "docx"), ("docx", "odt"),
            ("xlsx", "pdf"), ("xlsx", "ods"), ("xls", "pdf"), ("xls", "xlsx"),
            ("xls", "csv"), ("csv", "pdf"), ("ods", "pdf"), ("ods", "xlsx"),
            ("pptx", "pdf"), ("ppt", "pdf"), ("ppt", "pptx"), ("odp", "pdf"),
            ("odp", "pptx"),
        }
        if (e, t) in lo_ok:
            out = _libreoffice(src, t, out_dir)
        else:
            raise ConversionError(f"Conversion {e} -> {t} is not implemented.")
    if not out.exists() or out.stat().st_size == 0:
        raise ConversionError("Conversion produced no output.")
    return out
