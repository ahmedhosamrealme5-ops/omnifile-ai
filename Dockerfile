# OmniFile AI - all-in-one image: frontend build + FastAPI backend + document engines
FROM node:20-slim AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json* ./
RUN npm install --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.11-slim
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    libreoffice-writer libreoffice-calc libreoffice-impress \
    tesseract-ocr tesseract-ocr-eng tesseract-ocr-ara \
    pandoc chromium \
    fonts-liberation fonts-noto-core fonts-hosny-amiri \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./backend/
COPY --from=frontend /app/frontend/dist ./frontend/dist
COPY run.sh ./
RUN chmod +x run.sh

ENV CHROME_BIN=/usr/bin/chromium \
    TESSDATA_PREFIX=/usr/share/tesseract-ocr/5/tessdata \
    OMNIFILE_MAX_UPLOAD_MB=8 \
    PYTHONUNBUFFERED=1
EXPOSE 8899
CMD ["./run.sh"]
