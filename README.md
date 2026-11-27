# OmniFile AI

One Platform. Every File. Endless Possibilities.

An all-in-one document platform: upload, preview, convert, edit PDFs, OCR scanned
documents (English + Arabic), and ask questions about your files. React + TypeScript +
Vite + Tailwind frontend, Python FastAPI backend, fully open-source processing stack.

## What is implemented (all verified by an automated test suite)

- Upload: drag & drop, multi-file, extension whitelist, magic-byte content sniffing,
  25 MB limit, clear errors, suggested actions per file type.
- Conversions (registry-driven; only implemented pairs are advertised):
  PDF→DOCX/TXT/PNG/JPG, DOCX→PDF/TXT/HTML/MD/ODT, DOC/ODT/RTF→PDF/DOCX,
  TXT→PDF/DOCX, MD→HTML/PDF/DOCX, HTML→PDF/DOCX, XLSX→CSV/PDF/ODS,
  XLS→XLSX/CSV/PDF, CSV→XLSX/PDF, ODS→XLSX/PDF, PPTX/PPT/ODP→PDF (+PPT/ODP→PPTX),
  EPUB→HTML/PDF, JPG/PNG/WEBP/BMP/TIFF/GIF between each other and to PDF.
- PDF tools: merge, split by ranges, rotate, delete pages, reorder, extract pages,
  compress, page numbers, diagonal watermark, AES-256 protect, unlock with password,
  extract images, extract text, highlight found text, sticky-note annotations,
  add an image to a page, metadata viewer, page thumbnails.
  (Freehand drawing on PDFs is not implemented.)
- Preview: PDF and images in-browser; text extraction preview for TXT/MD/CSV/JSON/XML/DOCX.
- Office editor (format-specific modules, never a fake universal editor; edits save a new copy,
  the original is never touched):
  DOCX (full edit): paragraph text, heading styles, bold/italic/underline, table cells,
    add paragraphs.
  XLSX (full edit): sheet tabs, cell values and formulas, insert/delete rows and columns,
    add sheets, export to XLSX/CSV via the converter.
  PPTX (partial edit, labeled as such): text of existing text boxes, add/delete/reorder slides.
- OCR: Tesseract with English + Arabic, multi-page PDFs, page-referenced text output.
- AI assistant: works fully offline - extractive summaries (short/medium/detailed) and
  document Q&A with page-referenced excerpts that never invents content.
  Translation uses an external provider only if you configure an API key;
  otherwise it says so honestly instead of faking output.
- File management: list, search, sort, rename, delete, download, details, history, stats.
- UX: English + Arabic with proper RTL layout, light/dark theme, responsive.
- Security: randomized stored names, path-traversal guards, content sniffing, size limits,
  private storage dir, 24 h auto-cleanup, rate limiting, original files never overwritten.

## Known limitations (honest list)

- No user accounts / auth in this build; it is a single-user local app.
- No real payment/subscription system (by design: no fake payments). Plan limits are
  config values, not enforced per-user.
- PDF→DOCX handles text PDFs; complex layouts and scanned pages lose fidelity (use OCR first).
- Office editing is structure-level, not pixel-level WYSIWYG: DOCX images/complex styling,
  XLSX charts/conditional formatting, and PPTX images/layouts/animations are preserved on save
  but not editable in the UI. PDF annotations/drawing are not implemented.
- Summaries are extractive (key sentences), not LLM-written, unless you set
  OMNIFILE_AI_API_KEY. XML/JSON/ZIP are preview-only.
- Conversions run in the request thread with timeouts, not a distributed queue.

## Run locally

System deps: Python 3.10+, Node 18+, LibreOffice, Tesseract (eng+ara data), Pandoc, Chromium/Chrome.

    cd backend && pip install -r requirements.txt
    cd ../frontend && npm install && npm run build
    cd .. && ./run.sh          # http://localhost:8899

Frontend dev mode: `cd frontend && npm run dev` (proxies /api to :8899).
Tests: `cd backend && python3 -m pytest tests/ -q`

## Deploy (free tiers) - researched November 2026

A ready multi-stage Dockerfile (frontend build + Python runtime with LibreOffice,
Tesseract eng+ara, pandoc, Chromium, Arabic fonts) is included. Heavy engines are
serialized behind a lock so the app fits small free-tier RAM.

Railway Free (recommended - genuinely card-free, per railway.com docs):
- $0 plan, no credit card required, $1 of usage included monthly; new accounts get a
  30-day trial with a one-time $5 grant and higher limits.
- Services sleep after 5-10 idle minutes and wake on the next request; a sleeping
  service costs nothing. Light personal use fits the included usage.
- Cap: 0.5 GB RAM per service - the reason uploads default to 8 MB here and heavy
  conversions run one at a time. Very large files may still fail on this tier.
- Steps: railway.com -> Login with GitHub -> New Project -> Deploy from GitHub repo ->
  pick omnifile-ai. Railway auto-detects the Dockerfile, builds it, then
  Settings -> Networking -> Generate Domain gives the public URL. No variables needed.

Not viable without payment (verified November 2026):
- Render now asks new accounts for card verification before deploying.
- Hugging Face Spaces requires a paid PRO plan for Docker SDK (only static HTML is free).
- Koyeb requires a credit card at signup (pre-authorization charge).
- Fly.io gives only a 7-day $1 credit without a card.

Docker run anywhere: `docker build -t omnifile . && docker run -p 8899:8899 omnifile`

## Project layout

    backend/app/main.py            FastAPI routes
    backend/app/registry.py        conversion compatibility registry
    backend/app/storage.py         file index, safe storage, cleanup
    backend/app/services/          convert, pdftools, ocr, ai
    backend/tests/test_api.py      15 end-to-end tests
    frontend/src/                  React SPA (pages per tool)
