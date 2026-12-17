"""Build the website and printable catalogue from shared test application notes."""
import json
from html import escape
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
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
red = "#b51239"
paper = "#edf2f5"
selection_note = "Selection checklist, not a model datasheet. Numeric limits and fitted features require the selected model's documentation."
specs = (
    ("Maximum compression force", "Working force range", "Force accuracy", "Force and travel resolution", "Platen dimensions", "Vertical test clearance", "Compression speed"),
    ("Maximum burst pressure", "Working pressure range", "Pressure accuracy", "Pressure resolution", "Clamping aperture", "Clamping pressure", "Pressure application rate"),
    ("Maximum edge-crush force", "Force range", "Force accuracy", "Force resolution", "Platen dimensions", "Specimen supports and clearance", "Compression speed"),
    ("Maximum ring-crush force", "Force range", "Force accuracy", "Force resolution", "Platen dimensions", "Ring holder and inserts", "Compression speed"),
    ("Maximum flat-crush force", "Force range", "Force accuracy", "Force resolution", "Platen dimensions", "Specimen area and cutter", "Compression speed"),
    ("Exposed test area", "Water volume", "Balance accuracy", "Balance resolution", "Clamping ring and seal", "Roller dimensions and mass", "Contact timing"),
    ("Maximum package mass", "Drop height range", "Height accuracy", "Height setting resolution", "Impact surface dimensions", "Package envelope and orientations", "Release mechanism"),
    ("Maximum test payload", "Frequency range", "Acceleration control accuracy", "Acceleration and displacement limits", "Platform dimensions", "Fixture and attachment points", "Supported vibration profiles"),
    ("Maximum puncture energy", "Working energy range", "Energy accuracy", "Energy resolution", "Puncture head configuration", "Clamping aperture", "Pendulum configuration"),
    ("Maximum measurable thickness", "Working thickness range", "Thickness accuracy", "Thickness resolution", "Presser foot dimensions", "Contact pressure and reach", "Measurement dwell"),
)
common_specs = ("Applicable method and configuration", "Frame dimensions (L x W x H)", "Installed equipment mass", "Power or utilities", "Operating temperature", "Operating humidity", "Guarding and stopping provisions")
assert len(specs) == len(tests) and all(len(fields + common_specs) == 14 for fields in specs)
safety = (
    ("EMERGENCY", "If there is immediate danger, stop the test if safe to do so. Use the emergency stop where fitted and follow the site's emergency procedure. Do not restart until authorised."),
    ("DANGER", "Keep clear of moving parts, falling loads and possible ejected specimens. Follow the model manual and keep fitted guards in place."),
    ("WARNING", "An emergency stop does not replace guarding or energy isolation. Have authorised personnel isolate applicable energy sources before servicing or clearing a jam."),
    ("NOTE", "Read the machine labels and the model-specific manual before installation, operation or maintenance. Stop controls and isolation procedures vary by model."),
    ("CAUTION", "Confirm fixture security, specimen limits and clearances before testing. Never exceed the ratings of the machine or accessories."),
    ("SAFETY MARKINGS", "Where fitted: Warning means consult the manual; Dangerous voltage means qualified personnel only; Protective earth identifies the designated protective-earth connection."),
)
safety_source = "https://www.hse.gov.uk/pubns/priced/l22.pdf#page=45"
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
    pdf.setFillColor(colors.HexColor(red))
    pdf.drawRightString(W - 48, H - 49, "ARMSTRONG")
    pdf.setFillColor(colors.HexColor(navy))
    pdf.setStrokeColor(colors.HexColor(red))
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
        frame(3 * i - 1 + part)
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
            img = ImageReader(str(image_dir / f"test-{i}.jpg"))
            iw, ih = img.getSize()
            width = iw * image_height / ih
            x = (W - width) / 2
            pdf.drawImage(img, x, 132, width=width, height=image_height)
            pdf.setFillColor(colors.HexColor(red))
            pdf.setFont("Helvetica-Bold", 8)
            pdf.drawString(x + 3, 132 + image_height - 9, "ARMSTRONG")
            para(image_note, 118, 8, 12, muted)
        pdf.showPage()
    frame(3 * i + 1)
    y = para(f"<b>{escape(name)}</b>", 726, 22, 27, red)
    y = para("<b>Technical specifications</b>", y - 15, 15, 20)
    y = para(selection_note, y - 10, 10, 15, muted) - 15
    for j, field in enumerate(specs[i - 1] + common_specs):
        if j % 2 == 0:
            pdf.setFillColor(colors.HexColor(paper))
            pdf.rect(48, y - 23, W - 96, 23, fill=1, stroke=0)
        pdf.setFillColor(colors.HexColor(navy))
        pdf.setFont("Helvetica-Bold", 10)
        pdf.drawString(57, y - 15, field)
        pdf.setFont("Helvetica", 9)
        pdf.drawString(W / 2 + 30, y - 15, "See selected model datasheet")
        y -= 23
    pdf.showPage()
frame(32)
y = para("<b>Emergency and Safety Notice</b>", 726, 24, 29, red)
for heading, note in safety:
    pdf.setFillColor(colors.HexColor(paper))
    pdf.rect(48, y - 82, W - 96, 68, fill=1, stroke=0)
    para(f"<b>{heading}</b>", y - 20, 10, 13, red)
    para(escape(note), y - 38, 10, 14)
    y -= 85
para(f'General safety reference: <link href="{safety_source}">HSE, Safe use of work equipment</link>.', y - 5, 9, 13)
pdf.showPage()
pdf.save()

def section(i, test):
    name, specimen, purpose = map(escape, test[:3])
    details = test[3]
    items = "".join(f"<li>{escape(item)}</li>" for item in details)
    rows = "".join(f'<tr><th scope="row">{field}</th><td>See selected model datasheet</td></tr>'
                   for field in specs[i - 1] + common_specs)
    return (f'<section id="test-{i}"><p class="label">{i:02d} / {specimen}</p><h2>{name}</h2><p>{purpose}</p>'
            f'<figure><div class="machine"><b>ARMSTRONG</b><img src="images/test-{i}.jpg" alt="Illustration of a {name}" loading="lazy"></div>'
            f'<figcaption>{image_note}</figcaption></figure><ol>{items}</ol>'
            f'<h3>Technical specifications</h3><p>{selection_note}</p><table><tbody>{rows}</tbody></table>'
            '<p><a href="#safety">Emergency and safety notice</a></p></section>')


links = "".join(f'<li><a href="#test-{i}">{escape(test[0])}</a></li>' for i, test in enumerate(tests, 1))
body = "".join(section(i, test) for i, test in enumerate(tests, 1))
safety_html = "".join(f'<div class="notice"><strong>{heading}</strong><p>{escape(note)}</p></div>' for heading, note in safety)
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
.machine{{position:relative;width:min(100%,360px);background:white}}.machine b{{position:absolute;top:4px;left:6px;color:{red};font-size:12px}}
table{{width:100%;border-collapse:collapse;border-top:2px solid {red};font-size:14px}}
th,td{{padding:8px;text-align:left;overflow-wrap:anywhere}}tr:nth-child(odd),.notice{{background:{paper}}}
.notice{{padding:12px 16px;margin-block:12px}}.notice strong{{color:{red}}}.notice p{{margin:4px 0 0}}
.label{{font-weight:700;color:#963041}}footer{{padding:25px 0;margin-top:24px}}@media(max-width:580px){{nav ol{{columns:1}}h1{{font-size:28px}}.wrap{{padding-inline:16px}}section{{padding:18px}}}}
</style></head><body>
<header><div class="wrap"><img src="../catalogues/brand/hungta-logo.png" alt=""><a href="../">Hung Ta Instrument</a></div></header>
<main class="wrap"><div class="intro"><h1>Carton and Corrugated Packaging Testing</h1>
<p>Compare tests for finished cartons, corrugated board, component paper and packed shipping units.</p>
<div class="actions"><a class="button" href="{cta}">Discuss your sample on WhatsApp</a><a class="button secondary" href="../catalogues/{filename}">Download catalogue (PDF)</a></div>
<nav aria-label="Tests"><ol>{links}</ol></nav><a href="#safety">Emergency and safety notice</a></div>{body}
<section id="safety"><h2>Emergency and Safety Notice</h2>{safety_html}<p>General safety reference: <a href="{safety_source}">HSE, Safe use of work equipment</a>.</p></section></main>
<footer><div class="wrap"><strong>Hung Ta Instrument</strong><br>{address}<br><a href="mailto:hungtatest@yahoo.com">hungtatest@yahoo.com</a> | <a href="tel:+60122201096">012-220 1096</a></div></footer></body></html>
""", encoding="utf-8")
