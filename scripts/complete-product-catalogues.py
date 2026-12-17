"""Replace legacy selection tables with published model specifications."""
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
numeric_title = "Technical specifications"
reference_data = json.loads((root / "scripts/product-reference-specs.json").read_text())
legacy_urls = {
    "armstrong-concrete-compression-tester": "armstrong-automatic-concrete-compression-tester.pdf",
    "armstrong-muffle-furnace-800c": "armstrong-800c-muffle-furnace.pdf",
    "armstrong-laboratory-balance-200g": "armstrong-200g-laboratory-balance.pdf",
    "armstrong-digital-scale-5kg": "armstrong-5kg-digital-weighing-scale.pdf",
}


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


def supplement(product, count, include_standards=False):
    data = BytesIO()
    c = Canvas(data, pagesize=layout["A4"])
    model = product["model"]
    reference = reference_data.get(product["id"])
    specs = list(product["specs"])
    if reference:
        specs.extend({"label": label, "value": value} for label, value in reference["rows"])
    specs.sort(key=lambda item: not bool(re.search(r"\d", str(item["value"]))))
    y = page(c, model, numeric_title, count + 1)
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
    if reference:
        label = "Source: " + reference["label"]
        bottom = line(c, label, y - 12, 9)
        c.linkURL(reference["url"], (48, bottom, W - 48, y - 12))
        y = bottom
    if include_standards and product.get("standards"):
        line(c, "Standards listed for this model: " + " / ".join(product["standards"]), y - 14, 9)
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
            index = len(old.pages) - 2
            if index < 0 or not ({marker, numeric_title} & set(old_text[index].splitlines())):
                continue
            writer = PdfWriter(clone_from=old)
            supplement_reader = PdfReader(BytesIO(supplement(product, index)))
            writer.remove_page(index)
            writer.insert_page(supplement_reader.pages[0], index)
            output = BytesIO()
            writer.write(output)
            revised = PdfReader(output)
            assert len(revised.pages) == len(old.pages)
            assert [p.extract_text() for i, p in enumerate(revised.pages) if i != index] == old_text[:index] + old_text[index + 1:]
            assert len(revised.pages[index].get("/Annots", [])) >= 3
            assert "Equipment selection guide" not in revised.pages[index].extract_text()
            path.write_bytes(output.getvalue())
            total += 1
    print(f"Processed {len(products)} product records, updated {total} PDF paths.")


if __name__ == "__main__":
    main()
