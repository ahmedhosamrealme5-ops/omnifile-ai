"""Explicit conversion compatibility registry.
Nothing is advertised here unless services/convert.py implements it."""

IMAGE_EXTS = {"jpg", "jpeg", "png", "webp", "bmp", "tiff", "gif"}

REGISTRY = {
    "pdf": [
        {"target": "docx", "engine": "pdf2docx", "limits": "Text-based PDFs. Complex layouts, scanned pages and some fonts may not survive."},
        {"target": "txt", "engine": "PyMuPDF", "limits": "Reading order is approximate for multi-column pages."},
        {"target": "png", "engine": "PyMuPDF", "limits": "One image per page, delivered as ZIP for multi-page files."},
        {"target": "jpg", "engine": "PyMuPDF", "limits": "One image per page, delivered as ZIP for multi-page files."},
    ],
    "docx": [
        {"target": "pdf", "engine": "LibreOffice", "limits": "High fidelity; fonts not installed on the server are substituted."},
        {"target": "txt", "engine": "python-docx", "limits": "Text only, no formatting."},
        {"target": "html", "engine": "pandoc", "limits": "Styles simplified."},
        {"target": "md", "engine": "pandoc", "limits": "Styles simplified."},
        {"target": "odt", "engine": "LibreOffice", "limits": "Good fidelity."},
    ],
    "doc": [
        {"target": "pdf", "engine": "LibreOffice", "limits": "Good fidelity."},
        {"target": "docx", "engine": "LibreOffice", "limits": "Good fidelity."},
    ],
    "odt": [
        {"target": "pdf", "engine": "LibreOffice", "limits": "Good fidelity."},
        {"target": "docx", "engine": "LibreOffice", "limits": "Good fidelity."},
    ],
    "rtf": [
        {"target": "pdf", "engine": "LibreOffice", "limits": "Good fidelity."},
        {"target": "docx", "engine": "LibreOffice", "limits": "Good fidelity."},
    ],
    "txt": [
        {"target": "pdf", "engine": "Chromium print", "limits": "Plain layout; handles Arabic shaping correctly."},
        {"target": "docx", "engine": "pandoc", "limits": "Plain paragraphs."},
    ],
    "md": [
        {"target": "html", "engine": "pandoc", "limits": ""},
        {"target": "pdf", "engine": "pandoc+Chromium", "limits": "Basic CSS styling applied."},
        {"target": "docx", "engine": "pandoc", "limits": "Styles simplified."},
    ],
    "html": [
        {"target": "pdf", "engine": "Chromium print", "limits": "External resources are not fetched."},
        {"target": "docx", "engine": "pandoc", "limits": "Styles simplified."},
    ],
    "xlsx": [
        {"target": "csv", "engine": "openpyxl", "limits": "First sheet only."},
        {"target": "pdf", "engine": "LibreOffice", "limits": "Print layout approximation."},
        {"target": "ods", "engine": "LibreOffice", "limits": ""},
    ],
    "xls": [
        {"target": "xlsx", "engine": "LibreOffice", "limits": ""},
        {"target": "csv", "engine": "LibreOffice", "limits": "First sheet only."},
        {"target": "pdf", "engine": "LibreOffice", "limits": "Print layout approximation."},
    ],
    "csv": [
        {"target": "xlsx", "engine": "openpyxl", "limits": "Single sheet."},
        {"target": "pdf", "engine": "LibreOffice", "limits": "Print layout approximation."},
    ],
    "ods": [
        {"target": "xlsx", "engine": "LibreOffice", "limits": ""},
        {"target": "pdf", "engine": "LibreOffice", "limits": ""},
    ],
    "pptx": [{"target": "pdf", "engine": "LibreOffice", "limits": "One slide per page."}],
    "ppt": [
        {"target": "pptx", "engine": "LibreOffice", "limits": ""},
        {"target": "pdf", "engine": "LibreOffice", "limits": "One slide per page."},
    ],
    "odp": [
        {"target": "pptx", "engine": "LibreOffice", "limits": ""},
        {"target": "pdf", "engine": "LibreOffice", "limits": ""},
    ],
    "epub": [
        {"target": "html", "engine": "pandoc", "limits": ""},
        {"target": "pdf", "engine": "pandoc+Chromium", "limits": "Basic styling."},
    ],
}

for img in ["jpg", "jpeg", "png", "webp", "bmp", "tiff", "gif"]:
    targets = [{"target": "pdf", "engine": "Pillow", "limits": "Single-page PDF."}]
    for t in ["jpg", "png", "webp", "bmp", "tiff"]:
        if t != img and not (img == "jpeg" and t == "jpg"):
            targets.append({"target": t, "engine": "Pillow",
                            "limits": "Animation lost for GIF; alpha flattened for JPEG."})
    REGISTRY[img] = targets

# formats with no conversions: preview only
PREVIEW_ONLY = {"xml", "json", "zip"}


def targets_for(ext: str):
    return REGISTRY.get(ext.lower(), [])
