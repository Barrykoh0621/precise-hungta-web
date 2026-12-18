"""Add the brand in the free header area without changing existing specifications."""
from pathlib import Path
from io import BytesIO
from subprocess import check_output
import pymupdf
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

root = Path(__file__).resolve().parents[1]
slugs = ("edge-crush-tester", "ring-crush-tester", "flat-crush-tester",
         "cobb-water-absorption-tester", "puncture-resistance-tester",
         "paperboard-thickness-gauge")
font = "C:/Windows/Fonts/arialbd.ttf"
pdfmetrics.registerFont(TTFont("ARMBrand", font))
out = root / "tmp" / "paper-brand-qa"
out.mkdir(parents=True, exist_ok=True)
for slug in slugs:
    path = root / "public/catalogues/products" / (slug + ".pdf")
    source = check_output(["git", "show", "HEAD:" + path.relative_to(root).as_posix()], cwd=root)
    doc = pymupdf.open(stream=source, filetype="pdf")
    original = [page.get_text() for page in doc]
    writer = PdfWriter(clone_from=PdfReader(BytesIO(source)))
    for page, target in zip(doc, writer.pages):
        region = pymupdf.Rect(page.rect.width - 179, 30, page.rect.width - 40, 58)
        assert not page.get_textbox(region).strip(), (slug, page.number)
        assert not any(pymupdf.Rect(b[:4]).intersects(region) for b in page.get_text("blocks")), (slug, page.number)
        buf = BytesIO()
        canvas = Canvas(buf, pagesize=(page.rect.width, page.rect.height))
        canvas.setFont("ARMBrand", 13)
        canvas.setFillColorRGB(.74,.08,.24)
        canvas.drawRightString(page.rect.width - 40, page.rect.height - 48, "ARMSTRONG")
        canvas.save()
        target.merge_page(PdfReader(buf).pages[0])
    buf = BytesIO()
    writer.write(buf)
    updated = buf.getvalue()
    doc.close()
    with pymupdf.open(stream=updated, filetype="pdf") as verified:
        assert len(verified) == len(original)
        for page, before in zip(verified, original):
            assert page.get_text().strip() == before.strip() + "\nARMSTRONG"
            page.get_pixmap(matrix=pymupdf.Matrix(0.85,0.85)).save(out / f"{slug}-{page.number+1}.png")
    path.write_bytes(updated)
    print(slug, len(original), "pages: brand added; original text unchanged")
