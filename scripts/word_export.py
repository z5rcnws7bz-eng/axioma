"""Convert the authoritative LaTeX manuscript to editable Word, with native equations."""
from pathlib import Path
from collections import Counter
import re
import subprocess

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1] / "manuscript"
BUILD = ROOT / "build"
EXPORT = ROOT / "releases/AXIOMA_Editable_Manuscript.docx"
TITLE = "Identifiability from Partition Information in Finite Boolean Dynamical Systems"
NAME = "Times New Roman"

labels = dict(re.findall(r"\\newlabel\{([^}]+)\}\{\{([^}]+)\}", (BUILD/"complete.aux").read_text()))
prefixes = {"eq":"equation", "tab":"table", "fig":"figure", "sec":"section", "lem":"lemma",
            "thm":"theorem", "prop":"proposition", "ass":"assumption", "def":"definition"}


def replace_ref(match):
    kind, keys = match.groups()
    refs = []
    for k in keys.split(","):
        k = k.strip()
        number = labels[k]
        if kind == "eqref":
            refs.append("(" + number + ")")
        else:
            tag = prefixes.get(k.split(":")[0], "section")
            refs.append((tag.capitalize() if kind == "Cref" else tag) + " " + number)
    return " and ".join(refs)


def flatten(source):
    def expand(match):
        p = ROOT / (match[1] + ".tex")
        return flatten(p.read_text())

    return re.sub(r"\\input\{(sections/[^}]+|tables/[^}]+)\}", expand, source)


body = (ROOT/"main.tex").read_text()
body = re.sub(r"(?s)^.*?\\setcounter\{page\}\{2\}", "", body)
body = re.sub(r"(?s)\\ifdefined\\includefullappendices.*?\\fi",
              lambda _: r"\clearpage\section*{Supplementary mathematics}"+"\n"+
              (ROOT/"appendices/all.tex").read_text(), body)
body = body.split(r"\bibliographystyle")[0]
body = flatten(body)
body = re.sub(r"\\(Cref|cref|eqref|ref)\{([^}]+)\}", replace_ref, body)
body = re.sub(r"\\includegraphics\[([^]]*)\]\{([a-z_]+)\.pdf\}",
              lambda m: r"\includegraphics[width=5.5in]{figures/"+m[2]+".png}", body)
def table_columns(match):
    spec = match[0]
    widths = (".21", ".72") if "lX@" in spec else (".18", ".23", ".24", ".24")
    return r"\begin{tabular}{" + "".join("p{" + w + r"\linewidth}" for w in widths) + "}"


body = re.sub(r"\\begin\{tabularx\}.*", table_columns, body)
body = body.replace(r"\end{tabularx}",r"\end{tabular}")
body = body.replace(r"\begin{algorithmic}[1]",r"\begin{verbatim}").replace(r"\end{algorithmic}",r"\end{verbatim}")
body = body.replace(r"\Require ","Input: ").replace(r"\State ","").replace(r"\For{","Repeat for ").replace(r"\EndFor","End repeat")
counters = Counter()
current_section = 0


def statements(match):
    global current_section
    if match[1] == "section":
        current_section += 1
        return match[0]
    kind = match[2]
    if kind == "proof":
        return r"\noindent\textit{Proof.} "
    counters[current_section] += 1
    number = labels.get(match[4], f"{current_section}.{counters[current_section]}")
    name = f" ({match[3]})" if match[3] else ""
    return r"\par\noindent\textbf{" + f"{kind.capitalize()} {number}{name}." + "} "


body = re.sub(r"\\(section)\{[^}]+\}|\\begin\{(definition|assumption|lemma|theorem|proposition|corollary|"
              r"conjecture|counterexample|remark|example|proof)\}(?:\[([^]]+)\])?(?:\\label\{([^}]+)\})?",
              statements, body)
body = re.sub(r"\\end\{(definition|assumption|lemma|theorem|proposition|corollary|"
              r"conjecture|counterexample|remark|example|proof)\}", r"\\par", body)
body = re.sub(r"\\label\{(eq:[^}]+)\}", lambda m: r"\qquad\text{(" + labels[m[1]] + ")}", body)
macros = (ROOT/"notation.tex").read_text()
header = (r"\documentclass{article}"+"\n"+macros+"\n"+
          r"\title{"+TITLE+"}\n"+r"\author{Jace E. Roman}"+"\n"+
          r"\date{12 December 2026}"+"\n"+r"\begin{document}"+"\n"+r"\maketitle"+"\n")
source = BUILD/"word.tex"
source.write_text(header+r"\noindent AXIOMA, qevora.research. Independent undergraduate researcher, Temple University, Philadelphia. Version 0.2."+
                  "\n\n"+body+"\n"+r"\section*{References}"+"\n"+r"\bibliography{references}"+"\n"+r"\end{document}")
subprocess.run(["pandoc", "--from=latex", "--to=docx", "--citeproc", "--number-sections",
                "--bibliography=references.bib", str(source), "-o", str(EXPORT)], cwd=ROOT, check=True)

doc = Document(EXPORT)
for style in doc.styles:
    style.font.name = NAME
    style.font.color.rgb = RGBColor.from_string("202B30")
    rpr = style.element.get_or_add_rPr()
    rf = rpr.rFonts
    if rf is not None:
        for key in ("asciiTheme","hAnsiTheme","eastAsiaTheme","cstheme"):
            rf.attrib.pop(qn("w:"+key), None)
for name,size in (("Normal",12),("Body Text",12),("Title",19),("Heading 1",15),("Heading 2",13),
                  ("Caption",10),("Source Code",10)):
    style = doc.styles[name]
    style.font.size = Pt(size)
    if name in ("Normal","Body Text"):
        style.paragraph_format.line_spacing = 1.1
        style.paragraph_format.space_after = Pt(6)
for section in doc.sections:
    section.page_width=Inches(8.5)
    section.page_height=Inches(11)
    section.top_margin=section.bottom_margin=section.left_margin=section.right_margin=Inches(1)
    footer=section.footer.paragraphs[0]
    footer.alignment=1
    field=OxmlElement("w:fldSimple")
    field.set(qn("w:instr"),"PAGE")
    footer._p.append(field)
for table in doc.tables:
    header_row=OxmlElement("w:tblHeader")
    table.rows[0]._tr.get_or_add_trPr().append(header_row)
    if [cell.text for cell in table.rows[0].cells][1:3] == ["Domain", "Maps"]:
        table.autofit = False
        widths = [0.32, 2.05, 0.84, 0.70, 0.68, 0.95, 0.96]
        for col, width in zip(table.columns, widths, strict=True):
            col.width = Inches(width)
        for row_number, row in enumerate(table.rows):
            if row_number == 1:
                row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
            for col, (cell, width) in enumerate(zip(row.cells, widths, strict=True)):
                cell.width = Inches(width)
                for paragraph in cell.paragraphs:
                    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT if col == 1 else WD_ALIGN_PARAGRAPH.RIGHT
                    paragraph.paragraph_format.keep_with_next = row_number < len(table.rows) - 1
                    paragraph.paragraph_format.space_after = Pt(2)
doc.save(EXPORT)
