"""Remove internal commercial language without rebuilding approved PDF pages."""
import re
from io import BytesIO
from pathlib import Path
from subprocess import check_output
from sys import argv

import pymupdf as pdf
from pypdf import PdfReader, PdfWriter

root = Path(__file__).resolve().parents[1]
remove = (
    "Confirm accessories, fixtures and supplied configuration in the quotation.",
    "Values below are not published in the available model data.",
    ", as shown in the quotation",
    "Confirm the machine configuration and accessories in your quotation.",
    "Confirm warranty and service terms in the Hung Ta quotation.",
    "Supplied configuration is subject to quotation.",
    "Confirm the applicable standards, current numerical values and supplied configuration with the quotation.",
    "Confirm the supplied configuration and accessories in the quotation.",
    "For quotation, provide the specimen material and size, test method, required force range, fixtures and report requirements.",
    "Warranty and service are governed by the Hung Ta quotation.",
    "Confirm fixtures, extensometer, computer and printer in the quotation",
    "Delivered configuration",
    "Send the specimen material and dimensions, required force range, test method and factory location.",
    "Confirm the supplied machine, fixtures and accessories in the quotation.",
)
replace = {
    "For a quotation": "Test planning",
    "Configuration & quotation": "Application selection",
    "Additional selection checks": "Equipment selection guide",
    "operating limit confirmed in quotation": "not the machine operating limit",
}
forbidden = re.compile(r"\bquotations?\b|\bto\s+be\s+(confirm|announc|continu)\w*|\b(?:TBC|TBA|TBD)\b|See selected model datasheet|Values below are not published", re.I)


def clean(path):
    use_head = "--from-head" in argv and path.name != "hung-ta-carton-testing-catalogue.pdf"
    source = (check_output(["git", "show", "HEAD:" + path.relative_to(root).as_posix()], cwd=root)
              if use_head else None)
    with (pdf.open(stream=source, filetype="pdf") if use_head else pdf.open(path)) as doc:
        changed = False
        for page in doc:
            edits = []
            for needle in (*remove, *replace):
                for box in page.search_for(needle):
                    edits.append((box, needle))
            if not edits:
                continue
            links = page.get_links()
            for box, _ in edits:
                band = pdf.Rect(box.x0, (box.y0 + box.y1) / 2 - 0.25,
                                box.x1, (box.y0 + box.y1) / 2 + 0.25)
                page.add_redact_annot(band, fill=False, cross_out=False)
            page.apply_redactions(images=0, graphics=0, text=0)
            for box, needle in edits:
                if needle not in replace:
                    continue
                size = min(box.height * .71, box.width / pdf.get_text_length(replace[needle], fontsize=1))
                page.insert_text((box.x0, box.y1 - box.height * .22), replace[needle],
                                 fontsize=size, color=(.09, .2, .3))
            assert links == page.get_links(), (path.name, page.number)
            changed = True
        for page in doc:
            match = forbidden.search(page.get_text())
            if match:
                raise ValueError((path.name, page.number + 1, match.group()))
        if changed:
            # Keep text strings and URI annotations in the catalogue pipeline's PDF encoding.
            output = BytesIO()
            PdfWriter(clone_from=PdfReader(BytesIO(doc.tobytes()))).write(output)
            path.write_bytes(output.getvalue())
        return changed


def main():
    paths = sorted((root / "public/catalogues").rglob("*.pdf"))
    revised = sum(clean(path) for path in paths)
    print(f"Checked {len(paths)} public PDFs; edited {revised}.")


if __name__ == "__main__":
    main()
