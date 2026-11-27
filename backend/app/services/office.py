"""Format-specific Office modules: structure extraction + real edit operations.
Edits always write a NEW file; originals are never touched."""
from pathlib import Path


class OfficeError(RuntimeError):
    pass


# ---------------- DOCX ----------------

def docx_structure(path: Path) -> dict:
    import docx
    from docx.table import Table
    from docx.text.paragraph import Paragraph
    d = docx.Document(str(path))
    blocks = []
    tables = []
    for child in d.element.body.iterchildren():
        if child.tag.endswith('}p'):
            p = Paragraph(child, d)
            blocks.append({"kind": "p", "index": len(blocks), "style": p.style.name,
                           "text": p.text})
        elif child.tag.endswith('}tbl'):
            t = Table(child, d)
            ti = len(tables)
            tables.append([[c.text for c in row.cells] for row in t.rows])
            blocks.append({"kind": "table", "index": len(blocks), "table": ti,
                           "rows": len(t.rows), "cols": len(t.columns)})
    return {"blocks": blocks, "tables": tables,
            "edit": "full",
            "note": "Full editing: paragraph text, headings, bold/italic/underline, table cells. "
                    "Images and complex styling are preserved but not editable here."}


def docx_edit(path: Path, out: Path, ops: list) -> Path:
    import docx
    d = docx.Document(str(path))
    paras = [p for p in d.paragraphs]  # order matches body iteration for paragraphs

    def para_at(block_index):
        # block_index counts paragraphs AND tables; map back
        from docx.text.paragraph import Paragraph
        i = 0
        for child in d.element.body.iterchildren():
            if child.tag.endswith('}p'):
                if i == block_index:
                    return Paragraph(child, d)
                i += 1
            elif child.tag.endswith('}tbl'):
                if i == block_index:
                    raise OfficeError("That block is a table, not a paragraph.")
                i += 1
        raise OfficeError(f"Paragraph block {block_index} not found.")

    for op in ops:
        kind = op.get("op")
        if kind == "set_text":
            p = para_at(int(op["index"]))
            text = str(op.get("text", ""))
            if p.runs:
                p.runs[0].text = text
                for r in p.runs[1:]:
                    r.text = ""
            else:
                p.add_run(text)
        elif kind == "set_style":
            p = para_at(int(op["index"]))
            style = str(op.get("style", "Normal"))
            try:
                p.style = d.styles[style]
            except KeyError:
                raise OfficeError(f"Unknown style '{style}'.")
        elif kind == "format":
            p = para_at(int(op["index"]))
            if not p.runs and p.text:
                p.add_run(p.text)
            for r in p.runs:
                if "bold" in op: r.bold = bool(op["bold"])
                if "italic" in op: r.italic = bool(op["italic"])
                if "underline" in op: r.underline = bool(op["underline"])
        elif kind == "add_paragraph":
            p = d.add_paragraph(str(op.get("text", "")))
            style = op.get("style")
            if style:
                try:
                    p.style = d.styles[str(style)]
                except KeyError:
                    pass
        elif kind == "set_cell":
            t = d.tables[int(op["table"])]
            t.rows[int(op["row"])].cells[int(op["col"])].text = str(op.get("text", ""))
        elif kind == "add_table":
            d.add_table(rows=int(op.get("rows", 2)), cols=int(op.get("cols", 2)))
        else:
            raise OfficeError(f"Unknown DOCX op '{kind}'.")
    d.save(str(out))
    return out


# ---------------- XLSX ----------------

MAX_ROWS, MAX_COLS = 300, 60


def xlsx_structure(path: Path) -> dict:
    import openpyxl
    wb = openpyxl.load_workbook(str(path), data_only=False)
    sheets = []
    for ws in wb.worksheets:
        rows = []
        for row in ws.iter_rows(min_row=1, max_row=min(ws.max_row, MAX_ROWS),
                                max_col=min(ws.max_column, MAX_COLS)):
            rows.append(["" if c.value is None else str(c.value) for c in row])
        sheets.append({"name": ws.title, "max_row": ws.max_row,
                       "max_col": ws.max_column, "rows": rows,
                       "truncated": ws.max_row > MAX_ROWS or ws.max_column > MAX_COLS})
    return {"sheets": sheets, "edit": "full",
            "note": "Full editing: cell values and formulas, insert/delete rows and columns. "
                    "Charts, images and conditional formatting are preserved but not editable here."}


def xlsx_edit(path: Path, out: Path, ops: list) -> Path:
    import openpyxl
    wb = openpyxl.load_workbook(str(path), data_only=False)
    for op in ops:
        kind = op.get("op")
        ws = wb[op.get("sheet", wb.sheetnames[0])]
        if kind == "set_cell":
            ws[str(op["cell"])] = op.get("value", "")
        elif kind == "insert_row":
            ws.insert_rows(int(op["row"]))
        elif kind == "delete_row":
            ws.delete_rows(int(op["row"]))
        elif kind == "insert_col":
            ws.insert_cols(int(op["col"]))
        elif kind == "delete_col":
            ws.delete_cols(int(op["col"]))
        elif kind == "add_sheet":
            wb.create_sheet(str(op.get("name", "Sheet"))[:31])
        else:
            raise OfficeError(f"Unknown XLSX op '{kind}'.")
    wb.save(str(out))
    return out


# ---------------- PPTX ----------------

def pptx_structure(path: Path) -> dict:
    from pptx import Presentation
    prs = Presentation(str(path))
    slides = []
    for i, slide in enumerate(prs.slides):
        shapes = []
        for sh in slide.shapes:
            if sh.has_text_frame and sh.text_frame.text.strip():
                shapes.append({"shape": len(shapes), "name": sh.name, "text": sh.text_frame.text})
        slides.append({"slide": i, "shapes": shapes})
    return {"slides": slides, "count": len(slides), "edit": "partial",
            "note": "Partial editing: text of existing text boxes, add/delete/reorder slides. "
                    "Images, layouts and animations are preserved but not editable here."}


def pptx_edit(path: Path, out: Path, ops: list) -> Path:
    from pptx import Presentation
    import copy
    prs = Presentation(str(path))
    sldIdLst = prs.slides._sldIdLst

    for op in ops:
        kind = op.get("op")
        if kind == "set_text":
            slide = prs.slides[int(op["slide"])]
            shapes = [sh for sh in slide.shapes if sh.has_text_frame and sh.text_frame.text.strip()]
            sh = shapes[int(op["shape"])]
            sh.text_frame.text = str(op.get("text", ""))
        elif kind == "add_slide":
            layout = prs.slide_layouts[min(1, len(prs.slide_layouts) - 1)]
            slide = prs.slides.add_slide(layout)
            title = op.get("title")
            if title and slide.shapes.title:
                slide.shapes.title.text = str(title)
        elif kind == "delete_slide":
            idx = int(op["slide"])
            if len(prs.slides) <= 1:
                raise OfficeError("Cannot delete the last slide.")
            ids = list(sldIdLst)
            rId = ids[idx].rId
            prs.part.drop_rel(rId)
            sldIdLst.remove(ids[idx])
        elif kind == "move_slide":
            frm, to = int(op["from"]), int(op["to"])
            ids = list(sldIdLst)
            el = ids[frm]
            sldIdLst.remove(el)
            sldIdLst.insert(to, el)
        else:
            raise OfficeError(f"Unknown PPTX op '{kind}'.")
    prs.save(str(out))
    return out
