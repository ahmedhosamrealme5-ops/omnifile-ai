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
Tesseract eng+ara, pandoc, Chromium, Arabic fonts) and a render.yaml blueprint are included.

Render free web service (recommended):
- 0.1 CPU / 512 MB RAM, 750 free instance-hours/month, no payment method required
  (they suspend instead of billing if you exceed included usage).
- Sleeps after 15 min idle (first request takes ~1 min to wake), filesystem is ephemeral
  (fine: the app auto-deletes files after 24 h anyway).
- Steps: create a Render account (GitHub or email), put this code in a GitHub repo,
  in Render: New -> Blueprint -> select the repo (render.yaml is detected) -> Deploy.
- 512 MB is tight for LibreOffice/Chromium; keep OMNIFILE_MAX_UPLOAD_MB=15 on the free tier.

Railway free plan: $1 of usage/month, no credit card, 0.5 GB RAM cap, sleeps when idle -
too tight to recommend for LibreOffice conversions.

Fly.io: without a card you only get a $1 credit that expires in 7 days; the usable free
tier ($5/month) requires adding a credit card - skipped to stay payment-free.

Docker run anywhere: `docker build -t omnifile . && docker run -p 8899:8899 omnifile`

## Project layout

    backend/app/main.py            FastAPI routes
    backend/app/registry.py        conversion compatibility registry
    backend/app/storage.py         file index, safe storage, cleanup
    backend/app/services/          convert, pdftools, ocr, ai
    backend/tests/test_api.py      15 end-to-end tests
    frontend/src/                  React SPA (pages per tool)
