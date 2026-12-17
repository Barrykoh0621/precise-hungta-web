"""Build the website and printable catalogue from shared test application notes."""
import json
from html import escape
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph

root = Path(__file__).resolve().parents[1]
public = root / "public"
tests = json.loads((root / "scripts/carton-tests.json").read_text())
assert len(tests) == 10 and all(len(test[3]) >= 10 for test in tests)
slug = "carton-testing-equipment-malaysia"
filename = "hung-ta-carton-testing-catalogue.pdf"
logo = public / "catalogues/brand/hungta-logo.png"
image_dir = public / slug / "images"
image_note = "AI-generated illustration; not a photo of an actual supplied model."
pdf = canvas.Canvas(str(public / "catalogues" / filename), pagesize=A4)
pdf.setTitle("Carton and Corrugated Packaging Testing | Hung Ta Instrument")
pdf.setAuthor("Hung Ta Instrument")
W, H = A4
navy = "#14273e"
muted = "#42566c"
cta = "https://wa.me/60122201096?text=Hi%20Hung%20Ta%2C%20I%20have%20a%20carton%20testing%20enquiry"
address = "109, Taman A.S.T., Jalan Sungai Ujong, 70200 Seremban, Negeri Sembilan, Malaysia"


def para(text, y, size=11, leading=17, colour=navy):
    style = ParagraphStyle("copy", fontName="Helvetica", fontSize=size, leading=leading,
                           textColor=colors.HexColor(colour))
    block = Paragraph(text, style)
    _, height = block.wrap(W - 96, H)
    assert y - height > 100
    block.drawOn(pdf, 48, y - height)
    return y - height


def frame(number):
    pdf.drawImage(str(logo), 47, H - 69, width=39, height=39, preserveAspectRatio=True, mask="auto")
    pdf.setFont("Helvetica-Bold", 15)
    pdf.setFillColor(colors.HexColor(navy))
    pdf.drawString(96, H - 49, "HUNG TA INSTRUMENT")
    pdf.setStrokeColor(colors.HexColor("#b42332"))
    pdf.line(48, H - 80, W - 48, H - 80)
    pdf.line(48, 81, W - 48, 81)
    pdf.setFont("Helvetica", 8)
    for y, line in [(65, "For sales and services: 012-220 1096 | 012-628 0096"),
                    (51, "hungtatest@yahoo.com | www.hungtainstrument.com.my"), (37, address)]:
        pdf.drawString(48, y, line)
    for line, match, y, url in [
        ("For sales and services: 012-220 1096 | 012-628 0096", "012-220 1096", 65, "https://wa.me/60122201096"),
        ("For sales and services: 012-220 1096 | 012-628 0096", "012-628 0096", 65, "https://wa.me/60126280096"),
        ("hungtatest@yahoo.com | www.hungtainstrument.com.my", "hungtatest@yahoo.com", 51, "mailto:hungtatest@yahoo.com"),
        ("hungtatest@yahoo.com | www.hungtainstrument.com.my", "www.hungtainstrument.com.my", 51, "https://www.hungtainstrument.com.my"),
    ]:
        x = 48 + pdf.stringWidth(line.split(match)[0], "Helvetica", 8)
        pdf.linkURL(url, (x, y - 2, x + pdf.stringWidth(match, "Helvetica", 8), y + 8))
    pdf.drawRightString(W - 48, 22, str(number))


frame(1)
y = para("<b>Carton and Corrugated Packaging Testing</b>", 720, 29, 34)
y = para("Application catalogue for finished packaging, corrugated board and component paper.", y - 18, 13, 20)
for i, (name, specimen, purpose, _) in enumerate(tests, 1):
    y = para(f"<b>{i:02d}.</b> {escape(name)} | {escape(specimen)}", y - 14)
y = para("The test descriptions help shortlist equipment. A model, fixture and test method must be matched to the actual specimen and acceptance criteria.", y - 28, 10, 16, muted)
pdf.showPage()
for i, (name, specimen, purpose, details) in enumerate(tests, 1):
    for part, label in enumerate(("Test application and specimen", "Results and equipment selection")):
        frame(2 * i + part)
        y = para(f"<b>{i:02d} / {label.upper()}</b>", 726, 10, 16, muted)
        y = para(f"<b>{escape(name)}</b>", y - 13, 26, 31)
        y = para(f"<b>Sample:</b> {escape(specimen)}", y - 20)
        y = para(escape(purpose), y - 14, 13, 19)
        for j, item in enumerate(details[part * 5:(part + 1) * 5], part * 5 + 1):
            y = para(f"<b>{j:02d}.</b> {escape(item)}", y - 29, 13, 20)
        if part == 1:
            para("<b>For an enquiry:</b> Share a sample photo, sample dimensions and your test requirement or customer specification.", y - 35, 11, 17, muted)
        else:
            image_height = min(210, y - 152)
            assert image_height >= 120, name
            pdf.drawImage(str(image_dir / f"test-{i}.jpg"), 48, 132,
                          width=W - 96, height=image_height, preserveAspectRatio=True)
            para(image_note, 118, 8, 12, muted)
        pdf.showPage()
pdf.save()

def section(i, test):
    name, specimen, purpose = map(escape, test[:3])
    details = test[3]
    items = "".join(f"<li>{escape(item)}</li>" for item in details)
    return (f'<section id="test-{i}"><p class="label">{i:02d} / {specimen}</p><h2>{name}</h2><p>{purpose}</p>'
            f'<figure><img src="images/test-{i}.jpg" alt="Illustration of a {name}" loading="lazy">'
            f'<figcaption>{image_note}</figcaption></figure><ol>{items}</ol></section>')


links = "".join(f'<li><a href="#test-{i}">{escape(test[0])}</a></li>' for i, test in enumerate(tests, 1))
body = "".join(section(i, test) for i, test in enumerate(tests, 1))
page = public / slug
page.mkdir(exist_ok=True)
(page / "index.html").write_text(f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Carton Testing Equipment Malaysia | Hung Ta Instrument</title>
<meta name="description" content="Compare ten carton, corrugated board and paper testing applications, from box compression and bursting to drop and vibration testing.">
<link rel="canonical" href="https://www.hungtainstrument.com.my/{slug}/">
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#f6f8fa;color:#14273e;font:16px/1.65 system-ui,sans-serif}}
.wrap{{max-width:1000px;margin:auto;padding:0 24px}}header,footer,section{{background:white}}
header .wrap{{display:flex;align-items:center;gap:16px;padding-block:16px}}header img{{width:42px;height:42px;object-fit:contain}}
header a{{font-weight:700;color:inherit;text-decoration:none}}h1{{font-size:34px;line-height:1.15}}h2{{font-size:24px;line-height:1.25}}
a{{color:#174b79}}.intro{{padding-block:30px}}.actions{{display:flex;gap:12px;flex-wrap:wrap}}
.button{{display:inline-block;background:#a91e31;color:white;padding:9px 15px;border-radius:5px;text-decoration:none;font-weight:700}}
.secondary{{background:#e8eef4;color:#14273e}}nav ol{{columns:2;padding-left:22px}}nav li{{break-inside:avoid}}
section{{padding:26px;border-top:1px solid #dce4eb}}section ol{{padding-left:22px}}section li{{margin-block:8px}}
figure{{margin:18px 0 24px}}figure img{{display:block;width:min(100%,360px);height:240px;object-fit:contain;object-position:left center}}
figcaption{{font-size:13px;color:#42566c;margin-top:6px}}
.label{{font-weight:700;color:#963041}}footer{{padding:25px 0;margin-top:24px}}@media(max-width:580px){{nav ol{{columns:1}}h1{{font-size:28px}}.wrap{{padding-inline:16px}}section{{padding:18px}}}}
</style></head><body>
<header><div class="wrap"><img src="../catalogues/brand/hungta-logo.png" alt=""><a href="../">Hung Ta Instrument</a></div></header>
<main class="wrap"><div class="intro"><h1>Carton and Corrugated Packaging Testing</h1>
<p>Compare tests for finished cartons, corrugated board, component paper and packed shipping units.</p>
<div class="actions"><a class="button" href="{cta}">Discuss your sample on WhatsApp</a><a class="button secondary" href="../catalogues/{filename}">Download catalogue (PDF)</a></div>
<nav aria-label="Tests"><ol>{links}</ol></nav></div>{body}</main>
<footer><div class="wrap"><strong>Hung Ta Instrument</strong><br>{address}<br><a href="mailto:hungtatest@yahoo.com">hungtatest@yahoo.com</a> | <a href="tel:+60122201096">012-220 1096</a></div></footer></body></html>
""", encoding="utf-8")
