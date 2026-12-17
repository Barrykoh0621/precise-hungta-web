"""Keep original specification tables and fold new numeric data into page two."""
import json
from io import BytesIO
from pathlib import Path
from runpy import run_path

import pymupdf
from pypdf import PdfReader, PdfWriter

root = Path(__file__).resolve().parents[1]
public = root / "public"
layout = run_path(str(root / "scripts/complete-product-catalogues.py"))
products = json.loads((root / "tmp/catalogue-products.json").read_text(encoding="utf-8"))
references = layout["reference_data"]
detailed_rows = json.loads((root / "scripts/detailed-catalogue-rows.json").read_text())


def page_text(page):
    return page.extract_text().splitlines()


def revise(path, product):
    old = PdfReader(path)
    count = len(old.pages)
    if count < 4 or "Published model data" not in page_text(old.pages[-2]):
        return False
    assert "Emergency and Safety Notice" in page_text(old.pages[-1]), path
    writer = PdfWriter(clone_from=old)
    writer.remove_page(count - 2)
    writer.remove_page(count - 2)
    if product["id"] in references:
        assert count == 4 and "Parameter" in old.pages[1].extract_text(), path
        combined = PdfReader(BytesIO(layout["supplement"](product, 1, include_standards=True)))
        writer.remove_page(1)
        writer.insert_page(combined.pages[0], 1)
    renumbered = PdfReader(BytesIO(layout["supplement"](product, count - 3)))
    writer.add_page(renumbered.pages[1])
    out = BytesIO()
    writer.write(out)
    result = PdfReader(out)
    assert len(result.pages) == count - 1, path
    assert page_text(result.pages[0]) == page_text(old.pages[0]), path
    assert page_text(result.pages[-1]) == [
        str(count - 1) if t == str(count) else t for t in page_text(old.pages[-1])
    ], path
    if product["id"] not in references:
        assert list(map(page_text, result.pages[:-1])) == list(map(page_text, old.pages[:-2])), path
    else:
        merged = " ".join(result.pages[1].extract_text().split())
        for _, value in references[product["id"]]["rows"]:
            assert " ".join(value.split()) in merged, (path, value)
        for spec in product["specs"]:
            assert " ".join(spec["value"].split()) in merged, (path, spec)
        for standard in product.get("standards", []):
            assert standard in merged, (path, standard)
    assert all(len(page.get("/Annots", [])) >= 3 for page in result.pages), path
    path.write_bytes(out.getvalue())
    return True


def merge_detailed_tables(path, product):
    old = PdfReader(path)
    arm = product["id"] == "armstrong-arm-8001b-50kn"
    if len(old.pages) != (5 if arm else 4):
        return False
    assert "Technical specifications" in page_text(old.pages[1]), path
    assert ("Technical specifications" if arm else "Control and configuration") in page_text(old.pages[2]), path
    product = dict(product, specs=[
        {"label": label, "value": value} for label, value in detailed_rows[product["id"]]
    ])
    table = PdfReader(BytesIO(layout["supplement"](product, 1)))
    writer = PdfWriter(clone_from=old)
    writer.remove_page(1)
    writer.remove_page(1)
    writer.insert_page(table.pages[0], 1)
    writer.remove_page(len(writer.pages) - 1)
    safety = PdfReader(BytesIO(layout["supplement"](product, len(writer.pages) - 1)))
    writer.add_page(safety.pages[1])
    out = BytesIO()
    writer.write(out)
    with pymupdf.open(stream=out, filetype="pdf") as doc:
        def replace(page, box, label, size):
            band = pymupdf.Rect(box.x0, box.y0 + box.height * .48, box.x1, box.y0 + box.height * .52)
            page.add_redact_annot(band, fill=False)
            page.apply_redactions(images=0, graphics=0)
            page.insert_text((box.x0, box.y1 - box.height * .25), label, fontsize=size, color=(.09, .2, .3))

        cover = doc[0]
        replace(cover, cover.search_for("Technical specifications")[0], "Product overview", 12)
        if arm:
            accessories = doc[2]
            footer = pymupdf.Rect(535, 800, 565, 827)
            replace(accessories, accessories.search_for("4", clip=footer)[0], "3", 8)
        normalized = BytesIO()
        PdfWriter(clone_from=PdfReader(BytesIO(doc.tobytes()))).write(normalized)
    result = PdfReader(normalized)
    text = " ".join(result.pages[1].extract_text().split())
    for spec in product["specs"]:
        assert spec["value"] in text, (path, spec)
    assert all(len(page.get("/Annots", [])) >= 3 for page in result.pages)
    path.write_bytes(normalized.getvalue())
    return True


if __name__ == "__main__":
    updated = set()
    for product in products:
        paths = {public / product["catalogueUrl"]}
        alias = layout["legacy_urls"].get(product["id"])
        if alias:
            paths.add(public / "catalogues" / alias)
        for path in paths:
            revised = revise(path, product)
            if product["id"] in detailed_rows:
                revised = merge_detailed_tables(path, product) or revised
            if revised:
                updated.add(path)
    print(f"Reviewed {len(products)} products; consolidated {len(updated)} PDF paths.")
