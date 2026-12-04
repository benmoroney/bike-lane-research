"""Tile page 1 of each flyer PDF 2x2 onto one letter page (quarter sheets for cutting).
Run: .venv/bin/python tools/report/quarter_sheets.py"""
from pathlib import Path
from pypdf import PdfReader, PdfWriter, Transformation
D = Path(__file__).resolve().parents[2] / "report" / "flyer"
for name in ["flyer", "flyer-cantonese", "flyer-mandarin"]:
    src = PdfReader(D / f"{name}.pdf").pages[0]
    W, H = float(src.mediabox.width), float(src.mediabox.height)
    out = PdfWriter(); page = out.add_blank_page(width=W, height=H)
    for x in (0, W / 2):
        for y in (0, H / 2):
            page.merge_transformed_page(src, Transformation().scale(0.5).translate(x, y))
    with open(D / f"{name}_quarter_sheet.pdf", "wb") as f:
        out.write(f)
    print("wrote", f"{name}_quarter_sheet.pdf")
