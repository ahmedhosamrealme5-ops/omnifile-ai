"""End-to-end API tests: real files in, validated files out."""
import io
import os
import sys
import zipfile

import fitz
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def make_pdf(text="Hello OmniFile platform. The quarterly revenue reached 12500 EGP in Cairo.", pages=3):
    doc = fitz.open()
    for _ in range(pages):
        doc.new_page().insert_text((50, 80), text, fontsize=12)
    b = io.BytesIO()
    doc.save(b)
    doc.close()
    b.seek(0)
    return b


def make_png():
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (600, 200), "white")
    ImageDraw.Draw(img).text((30, 80), "Invoice total 999 EGP", fill="black")
    b = io.BytesIO()
    img.save(b, "PNG")
    b.seek(0)
    return b


@pytest.fixture(scope="module")
def pdf_id():
    r = client.post("/api/upload", files=[("files", ("test.pdf", make_pdf(), "application/pdf"))])
    assert r.status_code == 200 and r.json()["results"][0]["ok"]
    return r.json()["results"][0]["file"]["id"]


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert all(r.json()["engines"].values())


def test_reject_fake_pdf():
    r = client.post("/api/upload", files=[("files", ("fake.pdf", b"not a pdf", "application/pdf"))])
    assert r.json()["results"][0]["ok"] is False


def test_reject_bad_extension():
    r = client.post("/api/upload", files=[("files", ("evil.exe", b"MZ...", "application/x"))])
    assert r.json()["results"][0]["ok"] is False


def test_pdf_to_txt(pdf_id):
    r = client.post("/api/convert", json={"file_id": pdf_id, "target": "txt"})
    assert r.status_code == 200
    dl = client.get(f"/api/files/{r.json()['file']['id']}/download")
    assert b"12500 EGP" in dl.content


def test_pdf_to_docx(pdf_id):
    r = client.post("/api/convert", json={"file_id": pdf_id, "target": "docx"})
    assert r.status_code == 200 and r.json()["file"]["size"] > 1000


def test_pdf_to_png_zip(pdf_id):
    r = client.post("/api/convert", json={"file_id": pdf_id, "target": "png"})
    assert r.status_code == 200
    assert r.json()["file"]["ext"] == "zip"


def test_merge_split_rotate(pdf_id):
    m = client.post("/api/pdf/merge", json={"file_ids": [pdf_id, pdf_id]})
    assert m.status_code == 200
    mid = m.json()["file"]["id"]
    meta = client.get(f"/api/pdf/metadata/{mid}").json()["metadata"]
    assert meta["pages"] == 6
    s = client.post("/api/pdf/split", json={"file_id": mid, "pages": "1-3"})
    assert s.status_code == 200
    rot = client.post("/api/pdf/rotate", json={"file_id": pdf_id, "pages": "1", "angle": 90})
    assert rot.status_code == 200


def test_delete_pages_guard(pdf_id):
    r = client.post("/api/pdf/delete-pages", json={"file_id": pdf_id, "pages": "1-3"})
    assert r.status_code == 422


def test_protect_unlock_cycle(pdf_id):
    p = client.post("/api/pdf/protect", json={"file_id": pdf_id, "password": "test1234"})
    assert p.status_code == 200
    pid = p.json()["file"]["id"]
    bad = client.post("/api/pdf/unlock", json={"file_id": pid, "password": "wrong"})
    assert bad.status_code == 422
    good = client.post("/api/pdf/unlock", json={"file_id": pid, "password": "test1234"})
    assert good.status_code == 200


def test_xlsx_csv_roundtrip():
    import openpyxl
    wb = openpyxl.Workbook(); ws = wb.active
    ws.append(["a", "b"]); ws.append([1, 2])
    b = io.BytesIO(); wb.save(b); b.seek(0)
    up = client.post("/api/upload", files=[("files", ("t.xlsx", b, "application/vnd"))])
    fid = up.json()["results"][0]["file"]["id"]
    r = client.post("/api/convert", json={"file_id": fid, "target": "csv"})
    assert r.status_code == 200
    dl = client.get(f"/api/files/{r.json()['file']['id']}/download")
    assert b"a,b" in dl.content


def test_image_conversion():
    up = client.post("/api/upload", files=[("files", ("img.png", make_png(), "image/png"))])
    fid = up.json()["results"][0]["file"]["id"]
    for tgt in ("webp", "jpg", "pdf"):
        r = client.post("/api/convert", json={"file_id": fid, "target": tgt})
        assert r.status_code == 200, tgt
        assert r.json()["file"]["size"] > 100


def test_ocr_image():
    up = client.post("/api/upload", files=[("files", ("scan.png", make_png(), "image/png"))])
    fid = up.json()["results"][0]["file"]["id"]
    r = client.post("/api/ocr", json={"file_id": fid, "lang": "eng"})
    assert r.status_code == 200
    assert "999" in r.json()["text"]


def test_ai_summarize_and_ask(pdf_id):
    s = client.post("/api/ai/summarize", json={"file_id": pdf_id, "length": "short"})
    assert s.status_code == 200 and s.json()["summary"]
    a = client.post("/api/ai/ask", json={"file_id": pdf_id, "question": "What was the revenue?"})
    assert a.status_code == 200 and "12500" in a.json()["answer"]
    assert a.json()["sources"][0]["page"] == 1


def test_translate_honest_without_key(pdf_id):
    r = client.post("/api/ai/translate", json={"file_id": pdf_id, "target": "ar"})
    assert r.status_code == 503
    assert "API key" in r.json()["detail"]


def test_download_and_delete(pdf_id):
    r = client.get(f"/api/files/{pdf_id}/download")
    assert r.status_code == 200 and r.content.startswith(b"%PDF")
    d = client.delete(f"/api/files/{pdf_id}")
    assert d.status_code == 200
    assert client.get(f"/api/files/{pdf_id}/download").status_code in (404, 410)


def make_docx():
    import docx
    d = docx.Document()
    d.add_heading("Title", 0)
    d.add_paragraph("Original paragraph.")
    t = d.add_table(rows=1, cols=2)
    t.rows[0].cells[0].text = "A"; t.rows[0].cells[1].text = "B"
    b = io.BytesIO(); d.save(b); b.seek(0)
    return b


def test_docx_edit_cycle():
    up = client.post("/api/upload", files=[("files", ("e.docx", make_docx(), "application/vnd"))])
    fid = up.json()["results"][0]["file"]["id"]
    st = client.get(f"/api/office/structure/{fid}")
    assert st.status_code == 200 and st.json()["format"] == "docx"
    assert st.json()["blocks"][0]["style"] == "Title"
    r = client.post("/api/office/edit", json={"file_id": fid, "ops": [
        {"op": "set_text", "index": 1, "text": "Changed."},
        {"op": "set_style", "index": 1, "style": "Heading 1"},
        {"op": "format", "index": 1, "bold": True},
        {"op": "set_cell", "table": 0, "row": 0, "col": 1, "text": "Z"},
    ]})
    assert r.status_code == 200
    new = r.json()["file"]["id"]
    st2 = client.get(f"/api/office/structure/{new}").json()
    assert st2["blocks"][1]["text"] == "Changed." and st2["blocks"][1]["style"] == "Heading 1"
    assert st2["tables"][0][0][1] == "Z"
    # original untouched
    assert client.get(f"/api/office/structure/{fid}").json()["blocks"][1]["text"] == "Original paragraph."


def test_xlsx_edit_cycle():
    import openpyxl
    wb = openpyxl.Workbook(); ws = wb.active
    ws["A1"] = 1; ws["A2"] = "=A1*2"
    b = io.BytesIO(); wb.save(b); b.seek(0)
    up = client.post("/api/upload", files=[("files", ("e.xlsx", b, "application/vnd"))])
    fid = up.json()["results"][0]["file"]["id"]
    st = client.get(f"/api/office/structure/{fid}").json()
    assert st["sheets"][0]["rows"][1][0] == "=A1*2"
    r = client.post("/api/office/edit", json={"file_id": fid, "ops": [
        {"op": "set_cell", "cell": "B1", "value": 42},
        {"op": "insert_row", "row": 1},
        {"op": "add_sheet", "name": "S2"},
    ]})
    assert r.status_code == 200
    st2 = client.get(f"/api/office/structure/{r.json()['file']['id']}").json()
    assert len(st2["sheets"]) == 2


def test_pptx_edit_cycle():
    from pptx import Presentation
    prs = Presentation()
    s1 = prs.slides.add_slide(prs.slide_layouts[0])
    s1.shapes.title.text = "First"
    prs.slides.add_slide(prs.slide_layouts[1])
    b = io.BytesIO(); prs.save(b); b.seek(0)
    up = client.post("/api/upload", files=[("files", ("e.pptx", b, "application/vnd"))])
    fid = up.json()["results"][0]["file"]["id"]
    st = client.get(f"/api/office/structure/{fid}").json()
    assert st["count"] == 2 and st["edit"] == "partial"
    r = client.post("/api/office/edit", json={"file_id": fid, "ops": [
        {"op": "set_text", "slide": 0, "shape": 0, "text": "Renamed"},
        {"op": "move_slide", "from": 1, "to": 0},
        {"op": "add_slide", "title": "Third"},
    ]})
    assert r.status_code == 200
    st2 = client.get(f"/api/office/structure/{r.json()['file']['id']}").json()
    assert st2["count"] == 3
    titles = [sh["text"] for sl in st2["slides"] for sh in sl["shapes"]]
    assert "Renamed" in titles and "Third" in titles


def test_highlight_annotate_addimage():
    up = client.post("/api/upload", files=[("files", ("h.pdf", make_pdf(), "application/pdf"))])
    fid = up.json()["results"][0]["file"]["id"]
    r = client.post("/api/pdf/highlight", json={"file_id": fid, "text": "revenue"})
    assert r.status_code == 200 and r.json()["hits"] >= 3
    bad = client.post("/api/pdf/highlight", json={"file_id": fid, "text": "zzz-not-present"})
    assert bad.status_code == 422
    a = client.post("/api/pdf/annotate", json={"file_id": fid, "page": 1, "text": "Check this"})
    assert a.status_code == 200
    upi = client.post("/api/upload", files=[("files", ("logo.png", make_png(), "image/png"))])
    iid = upi.json()["results"][0]["file"]["id"]
    im = client.post("/api/pdf/add-image", json={"file_id": fid, "image_id": iid, "page": 1})
    assert im.status_code == 200
    # verify outputs are valid PDFs
    dl = client.get(f"/api/files/{im.json()['file']['id']}/download")
    assert dl.content.startswith(b"%PDF")


def test_usage_endpoint():
    r = client.get("/api/usage")
    assert r.status_code == 200
    body = r.json()
    assert body["plan"] == "free" and "used_today" in body and body["daily_actions_limit"] > 0
