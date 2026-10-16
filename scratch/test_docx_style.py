import os
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

doc = docx.Document()
tbl = doc.add_table(rows=1, cols=1)
cell = tbl.cell(0, 0)
tcPr = cell._tc.get_or_add_tcPr()
shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="F0F4F8"/>')
tcPr.append(shd)

borders = parse_xml(
    f'<w:tcBorders {nsdecls("w")}>'
    f'<w:top w:val="none"/>'
    f'<w:left w:val="single" w:sz="36" w:space="0" w:color="206095"/>'
    f'<w:bottom w:val="none"/>'
    f'<w:right w:val="none"/>'
    f'</w:tcBorders>'
)
tcPr.append(borders)

p = cell.paragraphs[0]
r = p.add_run("Test Callout Content")
r.font.name = "Calibri"

out_path = os.path.join(os.path.dirname(__file__), "test_doc.docx")
doc.save(out_path)
print("Docx styling succeeded, saved to:", out_path)
