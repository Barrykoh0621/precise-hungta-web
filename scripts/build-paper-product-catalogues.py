"""Build individual application catalogues using the standard product PDF layout."""
import json
from pathlib import Path
from runpy import run_path
from types import SimpleNamespace

from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import ImageReader

root = Path(__file__).resolve().parents[1]
public = root / "public"
layout = run_path(str(root / "scripts/expand-short-catalogues.py"))
para, furniture = layout["para"], layout["furniture"]
W, H = layout["WIDTH"], layout["HEIGHT"]
tests = json.loads((root / "scripts/carton-tests.json").read_text())
references = json.loads((root / "scripts/paper-reference-specs.json").read_text())
equipment = {
    3: "edge-crush-tester",
    4: "ring-crush-tester",
    5: "flat-crush-tester",
    6: "cobb-water-absorption-tester",
    9: "puncture-resistance-tester",
    10: "paperboard-thickness-gauge",
}
safety = [
    ("EMERGENCY", "Stop work if safe and use the emergency stop where fitted. Follow the site's emergency procedure. Do not restart until authorised."),
    ("DANGER", "Keep clear of moving parts and fixtures. Observe the guards and equipment markings described in the model manual."),
    ("WARNING", "An emergency stop does not replace guarding or energy isolation."),
    ("NOTE", "Read the model-specific operating instructions before use. This notice is general guidance."),
    ("CAUTION", "Keep within the rated operating and specimen limits. Use the correct fixtures for the method."),
    ("SAFETY MARKINGS", "Where fitted, refer to the model manual for warning, dangerous voltage and protective earth symbols."),
]


def block(c, text, y, size=10, bold=False):
    p = para(text, size, bold)
    _, height = p.wrap(W - 96, H)
    assert y - height > 96, text
    p.drawOn(c, 48, y - height)
    return y - height


def branded_furniture(c, page):
    furniture(c, SimpleNamespace(page=page))
    c.setFont(layout["BOLD"], 13)
    c.setFillColor(layout["RED"])
    c.drawRightString(W - 40, H - 48, "ARMSTRONG")


def build(i, slug):
    title, specimen, purpose, details = tests[i - 1]
    c = Canvas(str(public / "catalogues/products" / (slug + ".pdf")), pagesize=layout["A4"])
    c.setTitle(f"{title} | Hung Ta Instrument")
    c.setAuthor("Hung Ta Instrument")
    branded_furniture(c, 1)
    y = block(c, title, H - 106, 23, True) - 12
    y = block(c, f"Typical specimen: {specimen}", y, 11, True) - 8
    y = block(c, purpose, y, 11) - 15
    img = ImageReader(str(public / f"carton-testing-equipment-malaysia/images/test-{i}.jpg"))
    iw, ih = img.getSize()
    height = 222
    width = height * iw / ih
    x = (W - width) / 2
    c.drawImage(img, x, y - height, width, height)
    c.setFont(layout["BOLD"], 9)
    c.setFillColor(layout["RED"])
    c.drawString(x, y - 12, "ARMSTRONG")
    y = block(c, "AI-generated illustration; not a photograph of a supplied model.", y - height - 6, 8) - 18
    for index, detail in enumerate(details[:5], 1):
        y = block(c, f"{index:02d}. {detail}", y) - 9
    c.showPage()
    branded_furniture(c, 2)
    y = block(c, title, H - 108, 18, True) - 13
    reference = references[slug]
    y = block(c, "Reference technical specifications", y, 13, True) - 7
    y = block(c, reference["model"], y, 10, True) - 4
    y = block(c, "Published configuration for the named reference model; separate from the cover illustration.", y, 9) - 7
    for j, (field, value) in enumerate(reference["rows"]):
        p = para(value, 9)
        _, height = p.wrap(W - 254, H)
        row = max(23, height + 5)
        if j % 2 == 0:
            c.setFillColor(layout["PALE"])
            c.rect(48, y - row, W - 96, row, stroke=0, fill=1)
        block(c, field, y - 2, 9, True)
        p.drawOn(c, 206, y - height - 2)
        y -= row
    bottom = block(c, "Source: Hung Ta published equipment catalogue", y - 8, 9)
    c.linkURL(reference["source"], (48, y - 23, 255, y - 6))
    if slug == "ring-crush-tester":
        method_y = bottom - 9
        bottom = block(c, "ISO 12192:2011 specimen thickness: 100-580 micrometres.", method_y, 9)
        c.linkURL("https://www.iso.org/standard/51263.html", (48, bottom, 310, method_y))
    y = block(c, "Results and application", bottom - 18, 13, True) - 8
    for index, detail in enumerate(details[5:], 6):
        y = block(c, f"{index:02d}. {detail}", y) - 8
    c.showPage()
    branded_furniture(c, 3)
    y = block(c, "Emergency and Safety Notice", H - 108, 21, True) - 18
    for heading, note in safety:
        y = block(c, heading, y, 11, True) - 4
        y = block(c, note, y) - 17
    c.showPage()
    c.save()


for i, slug in equipment.items():
    build(i, slug)
