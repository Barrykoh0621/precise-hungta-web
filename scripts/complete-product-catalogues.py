"""Append model selection and general safety pages without altering original pages."""
import json
import re
from io import BytesIO
from pathlib import Path
from subprocess import check_output
from sys import argv
from types import SimpleNamespace
from runpy import run_path

from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen.canvas import Canvas

root = Path(__file__).resolve().parents[1]
layout = run_path(str(root / "scripts/expand-short-catalogues.py"))
para, furniture = layout["para"], layout["furniture"]
W, H = layout["WIDTH"], layout["HEIGHT"]
red, pale = layout["RED"], layout["PALE"]
public = root / "public"
marker = "Model specifications and selection"
legacy_urls = {
    "armstrong-concrete-compression-tester": "armstrong-automatic-concrete-compression-tester.pdf",
    "armstrong-muffle-furnace-800c": "armstrong-800c-muffle-furnace.pdf",
    "armstrong-laboratory-balance-200g": "armstrong-200g-laboratory-balance.pdf",
    "armstrong-digital-scale-5kg": "armstrong-5kg-digital-weighing-scale.pdf",
}
families = {
    "weigh": "Capacity|Readability|Repeatability|Linearity|Minimum usable load|Platform dimensions|Tare range|Stabilisation time",
    "furnace": "Maximum temperature|Continuous operating temperature|Chamber size|Temperature uniformity|Control accuracy|Heating ramp|Controller programmes|Over-temperature protection",
    "thickness": "Measurement range|Accuracy|Resolution|Repeatability|Probe configuration|Contact geometry|Sample clearance|Calibration reference",
    "extensometer": "Gauge length|Extension range|Strain resolution|Accuracy class|Travel limits|Specimen attachment|Specimen shape and size|Signal interface",
    "shock": "Maximum payload|Peak acceleration|Pulse duration|Pulse shape|Table dimensions|Fixture interface|Shock direction|Measurement channels",
    "burst": "Working pressure range|Pressure accuracy|Pressure resolution|Clamping pressure|Clamping aperture|Diaphragm type|Specimen thickness limits|Pressure ramp",
    "hardness": "Hardness scales|Test force|Force tolerance|Indenter type|Dwell duration|Specimen height clearance|Throat depth|Reference blocks",
    "utm": "Maximum test force|Working force range|Force accuracy|Force resolution|Test clearance|Crosshead speed|Displacement resolution|Fixture compatibility",
    "vibration": "Payload|Frequency range|Acceleration range|Displacement range|Platform dimensions|Test axes|Fixture interface|Profile control",
    "dynamic": "Maximum load|Working amplitude|Frequency range|Cycle counter capacity|Motion control|Fixture setup|Specimen limits|Data acquisition",
    "paper": "Measurement principle|Working measurement range|Accuracy|Resolution|Specimen dimensions|Fixture geometry|Test speed|Result units",
    "rubber": "Test motion or loading mode|Cycle rate|Specimen dimensions|Fixture stations|Travel or angle range|Cycle counter|Endpoint criteria|Result units",
    "wires": "Wire or cable size range|Measurement range|Accuracy|Resolution|Grip or guide setup|Working span|Test speed or rate|Result units",
    "auto-parts": "Test motion or loading mode|Working load or displacement range|Control accuracy|Test speed or frequency|Fixture interface|Specimen envelope|Cycle capacity|Result outputs",
}
common = "Applicable test method|Installed dimensions|Installed mass|Power or utilities|Site installation requirements|Operating temperature|Operating humidity|Calibration provisions|Included accessories|Reporting options|Safeguards".split("|")


def fields(product):
    name = product["name"].lower()
    family = next((v for k, v in [
        (r"scale|balance", "weigh"), (r"furnace", "furnace"),
        (r"thickness", "thickness"), (r"burst", "burst"),
        (r"extensometer", "extensometer"), (r"shock", "shock"),
        (r"vibration", "vibration"), (r"compression", "utm"),
    ] if re.search(k, name)), product["category"])
    return families.get(family, families["dynamic"]).split("|") + common


def page(c, model, title, offset):
    furniture(c, SimpleNamespace(page=offset))
    c.setFont(layout["BOLD"], 12)
    c.setFillColor(red)
    c.drawRightString(W - 40, H - 45, model)
    return line(c, title, H - 112, 20, True) - 12


def line(c, text, y, size=10, bold=False, x=48, width=None):
    p = para(text, size, bold)
    _, height = p.wrap(width or W - 96, H)
    assert y - height > 90, text
    p.drawOn(c, x, y - height)
    return y - height


def supplement(product, count):
    data = BytesIO()
    c = Canvas(data, pagesize=layout["A4"])
    model = product["model"]
    specs = product["specs"]
    y = page(c, model, marker, count + 1)
    y = line(c, "Published model data", y, 12, True) - 7
    for j, spec in enumerate(specs):
        label, value = spec["label"], spec["value"]
        _, height = para(value, 9).wrap(W - 274, H)
        _, label_height = para(label, 9, True).wrap(174, H)
        row = max(height, label_height) + 5
        if j % 2 == 0:
            c.setFillColor(pale)
            c.rect(48, y - row, W - 96, row, fill=1, stroke=0)
        line(c, label, y - 2, 9, True, 53, 174)
        line(c, value, y - 2, 9, False, 226, W - 274)
        y -= row
    missing = []
    names = [s["label"].casefold() for s in specs]
    for field in fields(product):
        if not any(field.casefold() in n or n in field.casefold() for n in names):
            missing.append(field)
        if len(missing) >= max(0, 14 - len(specs)):
            break
    if len(specs) < 14:
        assert len(specs) + len(missing) >= 14, model
        y = line(c, "Additional selection checks", y - 16, 12, True) - 6
        y = line(c, "Values below are not published in the available model data.", y, 9) - 9
        for field in missing:
            y = line(c, field, y, 9) - 3
    c.showPage()
    y = page(c, model, "Emergency and Safety Notice", count + 2)
    for heading, note in (
        ("EMERGENCY", "If there is immediate danger, stop work if safe. Use the emergency stop where fitted and follow site emergency procedures. Do not restart until authorised."),
        ("DANGER", "Follow the model manual and equipment markings. Keep clear of model-specific hazards, including moving parts, hot surfaces or falling loads where applicable."),
        ("WARNING", "Do not bypass safeguards. An emergency stop does not replace guarding or isolation. Only authorised personnel may isolate applicable energy sources and service the equipment."),
        ("NOTE", "This is general guidance. Read the model-specific manual before installation, use or maintenance."),
        ("CAUTION", "Use compatible fixtures and stay within the rated specimen, load and operating limits."),
        ("SAFETY MARKINGS", "Where fitted, consult the manual for warning, dangerous voltage and protective earth symbols."),
    ):
        y = line(c, heading, y, 11, True) - 4
        y = line(c, note, y) - 18
    c.showPage()
    c.save()
    return data.getvalue()


def main():
    products = json.loads((root / "tmp/catalogue-products.json").read_text(encoding="utf-8"))
    total = 0
    for product in products:
        targets = {
            public / "catalogues/products" / (product["id"] + ".pdf"),
            public / product["catalogueUrl"],
        }
        if product["id"] in legacy_urls:
            targets.add(public / "catalogues" / legacy_urls[product["id"]])
        for path in sorted(targets):
            original = (check_output(["git", "show", "HEAD:" + path.relative_to(root).as_posix()], cwd=root)
                        if "--from-head" in argv else path.read_bytes())
            old = PdfReader(BytesIO(original))
            old_text = [p.extract_text() for p in old.pages]
            if any(marker in text for text in old_text):
                continue
            writer = PdfWriter(clone_from=old)
            writer.append(BytesIO(supplement(product, len(old.pages))))
            output = BytesIO()
            writer.write(output)
            revised = PdfReader(output)
            assert len(revised.pages) >= 2
            assert [p.extract_text() for p in revised.pages[:-2]] == old_text
            assert all(len(p.get("/Annots", [])) >= 3 for p in revised.pages[-2:])
            path.write_bytes(output.getvalue())
            total += 1
    print(f"Processed {len(products)} product records, updated {total} PDF paths.")


if __name__ == "__main__":
    main()
