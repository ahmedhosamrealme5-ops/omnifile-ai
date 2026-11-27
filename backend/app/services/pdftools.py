"""PDF toolbox built on PyMuPDF."""
import io
import zipfile
from pathlib import Path

import fitz


class PdfError(RuntimeError):
    pass


def _open(src: Path, password: str = ""):
    doc = fitz.open(src)
    if doc.needs_pass:
        if not password or not doc.authenticate(password):
            doc.close()
            raise PdfError("PDF is password-protected and the supplied password did not work.")
    return doc


def parse_pages(spec: str, total: int):
    """'1-3,5' -> sorted unique 0-based indices. 'all' -> everything."""
    spec = (spec or "all").strip().lower()
    if spec == "all":
        return list(range(total))
    pages = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            a, b = int(a), int(b)
            if a < 1 or b > total or a > b:
                raise PdfError(f"Invalid page range '{part}'. Document has {total} pages.")
            pages.update(range(a - 1, b))
        else:
            n = int(part)
            if n < 1 or n > total:
                raise PdfError(f"Page {n} out of range. Document has {total} pages.")
            pages.add(n - 1)
    if not pages:
        raise PdfError("No pages selected.")
    return sorted(pages)


def merge(paths, out: Path):
    doc = fitz.open()
    for p in paths:
        src = _open(p)
        doc.insert_pdf(src)
        src.close()
    if len(doc) == 0:
        raise PdfError("No pages to merge.")
    doc.save(out, garbage=3, deflate=True)
    doc.close()


def split(src: Path, ranges: str, out: Path) -> Path:
    """Split by ranges. Single range -> one PDF; several -> ZIP of PDFs."""
    doc = _open(src)
    total = len(doc)
    groups = [g.strip() for g in (ranges or "").split(";") if g.strip()]
    if not groups:
        raise PdfError("Provide page ranges, e.g. '1-3;4-6'.")
    outputs = []
    for i, g in enumerate(groups):
        part = fitz.open()
        part.insert_pdf(doc, from_page=parse_pages(g, total)[0],
                        to_page=parse_pages(g, total)[-1])
        # keep only selected pages if range is non-contiguous
        sel = parse_pages(g, total)
        part.close()
        part = fitz.open()
        for pg in sel:
            part.insert_pdf(doc, from_page=pg, to_page=pg)
        p = out.with_name(f"{out.stem}_part{i+1}.pdf")
        part.save(p)
        part.close()
        outputs.append(p)
    doc.close()
    if len(outputs) == 1:
        outputs[0].rename(out)
        return out
    zp = out.with_suffix(".zip")
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for p in outputs:
            z.write(p, p.name)
            p.unlink()
    return zp


def rotate(src: Path, pages: str, angle: int, out: Path):
    doc = _open(src)
    for i in parse_pages(pages, len(doc)):
        doc[i].set_rotation((doc[i].rotation + angle) % 360)
    doc.save(out)
    doc.close()


def delete_pages(src: Path, pages: str, out: Path):
    doc = _open(src)
    idx = parse_pages(pages, len(doc))
    if len(idx) >= len(doc):
        raise PdfError("Cannot delete every page.")
    doc.delete_pages(idx)
    doc.save(out)
    doc.close()


def reorder(src: Path, order: str, out: Path):
    doc = _open(src)
    total = len(doc)
    seq = [int(x) - 1 for x in order.split(",")]
    if sorted(seq) != list(range(total)):
        raise PdfError(f"Order must be a permutation of 1..{total}.")
    doc.select(seq)
    doc.save(out)
    doc.close()


def extract_pages(src: Path, pages: str, out: Path):
    doc = _open(src)
    new = fitz.open()
    for i in parse_pages(pages, len(doc)):
        new.insert_pdf(doc, from_page=i, to_page=i)
    new.save(out)
    new.close()
    doc.close()


def compress(src: Path, out: Path):
    doc = _open(src)
    # downscale large embedded images + garbage collect
    for page in doc:
        for img in page.get_images(full=True):
            xref = img[0]
            pix = fitz.Pixmap(doc, xref)
            if pix.width > 1200:
                scale = 1200 / pix.width
                pix = fitz.Pixmap(pix, 0) if pix.alpha else pix
                newpix = fitz.Pixmap(doc, xref)
                newpix.set_dpi(int(96 * scale * 2), int(96 * scale * 2))
            pix = None
    doc.save(out, garbage=4, deflate=True, deflate_images=True, deflate_fonts=True,
             use_objstms=1)
    doc.close()


def add_page_numbers(src: Path, out: Path):
    doc = _open(src)
    for i, page in enumerate(doc):
        r = page.rect
        page.insert_text((r.width / 2 - 10, r.height - 20), str(i + 1), fontsize=10)
    doc.save(out)
    doc.close()


def watermark(src: Path, text: str, out: Path):
    doc = _open(src)
    for page in doc:
        r = page.rect
        pt = fitz.Point(r.width / 5, r.height / 2)
        page.insert_text(pt, text, fontsize=40, morph=(pt, fitz.Matrix(45)),
                         color=(0.5, 0.5, 0.5), render_mode=1, fill_opacity=0.3)
    doc.save(out)
    doc.close()


def protect(src: Path, password: str, out: Path):
    doc = _open(src)
    doc.save(out, encryption=fitz.PDF_ENCRYPT_AES_256,
             user_pw=password, owner_pw=password)
    doc.close()


def unlock(src: Path, password: str, out: Path):
    doc = _open(src, password)
    doc.save(out, encryption=fitz.PDF_ENCRYPT_NONE)
    doc.close()


def extract_text(src: Path) -> str:
    doc = _open(src)
    text = "\n\n".join(p.get_text() for p in doc)
    doc.close()
    return text


def extract_images(src: Path, out_zip: Path):
    doc = _open(src)
    count = 0
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as z:
        seen = set()
        for pno, page in enumerate(doc):
            for img in page.get_images(full=True):
                xref = img[0]
                if xref in seen:
                    continue
                seen.add(xref)
                info = doc.extract_image(xref)
                z.writestr(f"page{pno+1}_img{xref}.{info['ext']}", info["image"])
                count += 1
    doc.close()
    if count == 0:
        out_zip.unlink(missing_ok=True)
        raise PdfError("No embedded images found.")
    return count


def metadata(src: Path):
    doc = _open(src)
    m = dict(doc.metadata)
    m["pages"] = len(doc)
    m["encrypted"] = doc.needs_pass
    doc.close()
    return m


def thumbnails(src: Path, out_dir: Path, fid: str):
    doc = _open(src)
    paths = []
    for i, page in enumerate(doc):
        pix = page.get_pixmap(dpi=40)
        p = out_dir / f"{fid}_thumb_{i}.png"
        pix.save(p)
        paths.append(p.name)
    doc.close()
    return paths


def highlight_text(src: Path, needle: str, out: Path):
    doc = _open(src)
    hits = 0
    for page in doc:
        for rect in page.search_for(needle):
            page.add_highlight_annot(rect)
            hits += 1
    if hits == 0:
        doc.close()
        raise PdfError(f"'{needle}' was not found in the document.")
    doc.save(out)
    doc.close()
    return hits


def add_annotation(src: Path, page_no: int, text: str, out: Path):
    doc = _open(src)
    idx = parse_pages(str(page_no), len(doc))
    page = doc[idx[0]]
    page.add_text_annot((40, 40), text)
    doc.save(out)
    doc.close()


def add_image(src: Path, page_no: int, img: Path, out: Path):
    doc = _open(src)
    idx = parse_pages(str(page_no), len(doc))
    page = doc[idx[0]]
    r = page.rect
    rect = fitz.Rect(r.width - 220, 40, r.width - 40, 200)
    page.insert_image(rect, filename=str(img))
    doc.save(out)
    doc.close()
