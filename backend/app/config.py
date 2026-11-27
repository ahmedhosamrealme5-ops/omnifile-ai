import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("OMNIFILE_DATA", BASE_DIR / "data"))
UPLOAD_DIR = DATA_DIR / "uploads"
PROCESSED_DIR = DATA_DIR / "processed"
INDEX_FILE = DATA_DIR / "index.json"
HISTORY_FILE = DATA_DIR / "history.json"

MAX_UPLOAD_MB = int(os.environ.get("OMNIFILE_MAX_UPLOAD_MB", "25"))
MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024
RETENTION_HOURS = int(os.environ.get("OMNIFILE_RETENTION_HOURS", "24"))

TESSDATA_PREFIX = os.environ.get("TESSDATA_PREFIX", "/home/sandbox/tessdata")
LIBREOFFICE_BIN = os.environ.get("LIBREOFFICE_BIN", "/usr/bin/soffice")
CHROME_BIN = os.environ.get("CHROME_BIN", "/usr/bin/google-chrome")
PANDOC_BIN = os.environ.get("PANDOC_BIN", "/usr/bin/pandoc")
TESSERACT_BIN = os.environ.get("TESSERACT_BIN", "/usr/bin/tesseract")

ALLOWED_EXTENSIONS = {
    "pdf", "docx", "doc", "txt", "rtf", "odt", "html", "md",
    "xlsx", "xls", "csv", "ods",
    "pptx", "ppt", "odp",
    "jpg", "jpeg", "png", "webp", "bmp", "tiff", "gif",
    "xml", "json", "epub", "zip",
}

for d in (UPLOAD_DIR, PROCESSED_DIR):
    d.mkdir(parents=True, exist_ok=True)
