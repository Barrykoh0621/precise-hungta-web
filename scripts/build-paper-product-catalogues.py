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
selection = json.loads((root / "scripts/paper-selection-notes.json").read_text())
references = json.loads((root / "scripts/paper-reference-specs.json").read_text())
equipment = {
    3: ("edge-crush-tester", "Maximum force|Working force range|Force accuracy|Force resolution|Platen dimensions|Specimen supports|Compression speed"),
    4: ("ring-crush-tester", "Maximum force|Working force range|Force accuracy|Force resolution|Platen dimensions|Ring holder and inserts|Compression speed"),
    5: ("flat-crush-tester", "Maximum force|Working force range|Force accuracy|Force resolution|Platen dimensions|Specimen area and cutter|Compression speed"),
    6: ("cobb-water-absorption-tester", "Exposed test area|Water volume|Balance accuracy|Balance resolution|Clamping ring and seal|Roller dimensions and mass|Contact time"),
    9: ("puncture-resistance-tester", "Maximum puncture energy|Working energy range|Energy accuracy|Energy resolution|Puncture head|Clamping aperture|Pendulum configuration"),
    10: ("paperboard-thickness-gauge", "Maximum thickness|Working thickness range|Accuracy|Resolution|Presser foot dimensions|Contact pressure|Measurement dwell"),
}
common = "Test method|Equipment dimensions|Installed mass|Utilities|Operating temperature|Operating humidity|Safeguards"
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


def build(i, slug, criteria):
    title, specimen, purpose, details = tests[i - 1]
    c = Canvas(str(public / "catalogues/products" / (slug + ".pdf")), pagesize=layout["A4"])
    c.setTitle(f"{title} | Hung Ta Instrument")
    c.setAuthor("Hung Ta Instrument")
    furniture(c, SimpleNamespace(page=1))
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
    furniture(c, SimpleNamespace(page=2))
    y = block(c, title, H - 108, 18, True) - 13
    y = block(c, "Results and application", y, 13, True) - 8
    for index, detail in enumerate(details[5:], 6):
        y = block(c, f"{index:02d}. {detail}", y) - 8
    reference = references[slug]
    y = block(c, "Reference technical specifications", y - 12, 13, True) - 7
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
    block(c, "Source: Hung Ta published equipment catalogue", y - 8, 9)
    c.linkURL(reference["source"], (48, y - 23, 255, y - 6))
    c.showPage()
    furniture(c, SimpleNamespace(page=3))
    y = block(c, "Equipment selection guide", H - 108, 18, True) - 9
    y = block(c, "Application requirements, not ratings of a specific machine.", y, 9) - 12
    fields = (criteria + "|" + common).split("|")
    notes = selection[slug] + [
        ("ISO 12192:2011 is a ring crush method for paper and board from 100 to 580 micrometres."
         if slug == "ring-crush-tester" else "Use the procedure specified by the customer or laboratory."),
        "Allow room for specimen handling, access and routine checks.",
        "Check the bench or floor rating for the instrument and accessories.",
        "Match the site's available supplies to the selected instrument.",
        "Follow the conditioning and test temperature in the applicable method.",
        "Control and record humidity when comparing paper and board results.",
        "Select appropriate guarding or handling controls for the test setup.",
    ]
    assert len(fields) == len(notes) == 14
    for j, (field, note) in enumerate(zip(fields, notes)):
        p = para(note, 9)
        _, height = p.wrap(W - 246, H)
        h = max(25, height + 8)
        if j % 2 == 0:
            c.setFillColor(layout["PALE"])
            c.rect(48, y - h, W - 96, h, stroke=0, fill=1)
        block(c, field, y - 2, 9, True)
        p.drawOn(c, 198, y - height - 2)
        y -= h
    if slug == "ring-crush-tester":
        label = "Test method reference: ISO 12192:2011"
        block(c, label, y - 10, 9)
        c.linkURL("https://www.iso.org/standard/51263.html", (48, y - 27, 225, y - 9))
    c.showPage()
    furniture(c, SimpleNamespace(page=4))
    y = block(c, "Emergency and Safety Notice", H - 108, 21, True) - 18
    for heading, note in safety:
        y = block(c, heading, y, 11, True) - 4
        y = block(c, note, y) - 17
    c.showPage()
    c.save()


for i, (slug, criteria) in equipment.items():
    build(i, slug, criteria)
