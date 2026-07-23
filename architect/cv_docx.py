"""
CV docx generator (replaces the missing Node pipeline). Content-agnostic: renders a
structured, already-linted CV dict to a two-page Word doc named per the standing
rule KiraAllen-<CompanyName>.docx, with a contact line of live hyperlinks and a
4-line tools section. It renders; it does not invent content (that is cv_architect's
job, and the content must come from the verified bullet library).
"""

import os
import re

from docx import Document
from docx.shared import Pt, RGBColor
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUTPUTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "outputs")


def _add_hyperlink(paragraph, text, url):
    part = paragraph.part
    r_id = part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    run = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    color = OxmlElement("w:color"); color.set(qn("w:val"), "0563C1"); rpr.append(color)
    u = OxmlElement("w:u"); u.set(qn("w:val"), "single"); rpr.append(u)
    run.append(rpr)
    t = OxmlElement("w:t"); t.text = text; run.append(t)
    hyperlink.append(run)
    paragraph._p.append(hyperlink)


def _filename(company):
    safe = re.sub(r"[^A-Za-z0-9]+", "", company)
    return "KiraAllen-%s.docx" % safe


def render(cv, company, outputs_dir=OUTPUTS):
    os.makedirs(outputs_dir, exist_ok=True)
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"; style.font.size = Pt(10.5)

    name = doc.add_paragraph()
    run = name.add_run("Kira M. Allen"); run.bold = True; run.font.size = Pt(16)

    # Contact line with live hyperlinks.
    contact = doc.add_paragraph()
    links = cv.get("contact", {}).get("links", [])
    for i, l in enumerate(links):
        if i:
            contact.add_run("  |  ")
        _add_hyperlink(contact, l["label"], l["url"])

    if cv.get("summary"):
        doc.add_paragraph(cv["summary"]).runs[0].italic = True

    for e in cv.get("experience", []):
        h = doc.add_paragraph()
        r = h.add_run("%s  |  %s" % (e.get("company", ""), e.get("role", ""))); r.bold = True
        for b in e.get("bullets", []):
            doc.add_paragraph(b, style="List Bullet")

    tools = cv.get("tools", [])
    if tools:
        t = doc.add_paragraph(); t.add_run("Tools").bold = True
        for line in tools[:4]:
            doc.add_paragraph(line)

    path = os.path.join(outputs_dir, _filename(company))
    doc.save(path)
    return path
