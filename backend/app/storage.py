"""File metadata index + safe on-disk storage. JSON-backed, single-user local app."""
import json
import re
import secrets
import threading
import time
from pathlib import Path

from .config import INDEX_FILE, HISTORY_FILE, UPLOAD_DIR, PROCESSED_DIR, RETENTION_HOURS

_lock = threading.Lock()


def _load(path: Path):
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return []
    return []


def _save(path: Path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)


def _safe_stem(name: str) -> str:
    stem = Path(name).stem[:80]
    stem = re.sub(r"[^\w\-. ]+", "_", stem, flags=re.UNICODE).strip() or "file"
    return stem


def new_record(original_name: str, ext: str, size: int, kind: str, source_id=None, extra=None):
    rid = secrets.token_hex(8)
    stored = f"{rid}_{_safe_stem(original_name)}.{ext}"
    folder = UPLOAD_DIR if kind == "upload" else PROCESSED_DIR
    rec = {
        "id": rid,
        "name": original_name,
        "stored_name": stored,
        "ext": ext,
        "size": size,
        "kind": kind,           # upload | processed
        "source_id": source_id, # for processed files, the upload they came from
        "created_at": time.time(),
        "extra": extra or {},
    }
    with _lock:
        items = _load(INDEX_FILE)
        items.append(rec)
        _save(INDEX_FILE, items)
    return rec, folder / stored


def get(rid: str):
    if not re.fullmatch(r"[0-9a-f]{16}", rid or ""):
        return None
    with _lock:
        for r in _load(INDEX_FILE):
            if r["id"] == rid:
                return r
    return None


def path_for(rec) -> Path:
    folder = UPLOAD_DIR if rec["kind"] == "upload" else PROCESSED_DIR
    p = (folder / rec["stored_name"]).resolve()
    # path-traversal guard
    if folder.resolve() not in p.parents:
        raise ValueError("invalid path")
    return p


def list_files():
    with _lock:
        return sorted(_load(INDEX_FILE), key=lambda r: r["created_at"], reverse=True)


def rename(rid: str, new_name: str):
    with _lock:
        items = _load(INDEX_FILE)
        for r in items:
            if r["id"] == rid:
                r["name"] = new_name[:120]
                _save(INDEX_FILE, items)
                return r
    return None


def delete(rid: str) -> bool:
    with _lock:
        items = _load(INDEX_FILE)
        rec = next((r for r in items if r["id"] == rid), None)
        if not rec:
            return False
        try:
            path_for(rec).unlink(missing_ok=True)
        except Exception:
            pass
        items = [r for r in items if r["id"] != rid]
        _save(INDEX_FILE, items)
        return True


def add_history(action: str, src_name: str, out_name: str, detail: str = ""):
    with _lock:
        h = _load(HISTORY_FILE)
        h.append({"ts": time.time(), "action": action, "source": src_name,
                  "output": out_name, "detail": detail})
        _save(HISTORY_FILE, h[-500:])


def history():
    with _lock:
        return list(reversed(_load(HISTORY_FILE)))


def cleanup_old():
    """Delete records/files older than RETENTION_HOURS."""
    cutoff = time.time() - RETENTION_HOURS * 3600
    removed = 0
    with _lock:
        items = _load(INDEX_FILE)
        keep = []
        for r in items:
            if r["created_at"] < cutoff:
                try:
                    path_for(r).unlink(missing_ok=True)
                    removed += 1
                except Exception:
                    pass
            else:
                keep.append(r)
        _save(INDEX_FILE, keep)
    return removed
