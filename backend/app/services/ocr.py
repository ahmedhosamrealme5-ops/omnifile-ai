"""OCR via Tesseract CLI (eng + ara)."""
import subprocess
import tempfile
from pathlib import Path

import fitz

from ..config import TESSERACT_BIN, TESSDATA_PREFIX
from .convert import HEAVY_LOCK
import os

ENV = {**os.environ, "TESSDATA_PREFIX": TESSDATA_PREFIX}


class OcrError(RuntimeError):
    pass


def _tess(img: Path, lang: str, extra=()):
    cmd = [TESSERACT_BIN, str(img), "stdout", "-l", lang, *extra]
    with HEAVY_LOCK:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=180, env=ENV)
    if p.returncode != 0:
        raise OcrError(p.stderr[:300])
    return p.stdout


def ocr_image(path: Path, lang: str = "eng+ara") -> str:
    return _tess(path, lang)


def ocr_pdf(src: Path, lang: str = "eng+ara") -> list:
    """Render each page at 200 dpi, OCR it. Returns [{'page': n, 'text': ...}]."""
    doc = fitz.open(src)
    results = []
    with tempfile.TemporaryDirectory() as td:
        for i, page in enumerate(doc):
            pix = page.get_pixmap(dpi=200)
            img = Path(td) / f"p{i}.png"
            pix.save(img)
            try:
                txt = _tess(img, lang)
            except OcrError as e:
                txt = f"[OCR failed on this page: {e}]"
            results.append({"page": i + 1, "text": txt})
    doc.close()
    return results


def detect_orientation(path: Path) -> str:
    p = subprocess.run([TESSERACT_BIN, str(path), "stdout", "-l", "osd", "--psm", "0"],
                       capture_output=True, text=True, timeout=60, env=ENV)
    for line in p.stderr.splitlines() + p.stdout.splitlines():
        if line.startswith("Rotate:"):
            return line.split(":", 1)[1].strip()
    return "unknown"
