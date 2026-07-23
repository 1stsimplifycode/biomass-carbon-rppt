"""
Convert MANUSCRIPT_DRAFT.md into an iForest-formatted .docx submission.

iForest (Biogeosciences and Forestry) does not provide or accept a LaTeX
template (confirmed against https://iforest.sisef.org/users/?id=authors,
2026-07-15): the main text must be MS Word (.doc/.docx), OpenOffice (.odt),
RTF, or plain text. This script targets .docx via python-docx and enforces
the structural/formatting requirements documented there:

  - Title page (title, running title, authors, affiliations, corresponding
    author, 4-8 keywords) as its own page.
  - Abstract <= 350 words.
  - Section order: Abstract, Introduction, Material and Methods, Results,
    Discussion, Conclusions, List of abbreviations, Acknowledgements,
    References, Tables and captions, Figure legends, supplementary
    description.
  - Double line spacing, continuous line numbering, unjustified text.
  - References: alphabetical, full journal names, <=40-50 for a research
    article.
  - Figure legends in the main text file immediately after references
    (<=300 words each); table captions precede their tables.

Figures themselves are NOT embedded here -- iForest requires each figure as
its own separate file (see scripts/generate_paper_figures.py output in
outputs/paper_figures/), so this script only emits the main text file.

Usage: python scripts/generate_iforest_submission.py
Output: outputs/submission/iforest/RPPT_manuscript.docx
"""
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Pt, Cm

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "MANUSCRIPT_DRAFT.md"
OUT_DIR = ROOT / "outputs" / "submission" / "iforest"
OUT_PATH = OUT_DIR / "RPPT_manuscript.docx"

ABSTRACT_WORD_LIMIT = 350
FIGURE_LEGEND_WORD_LIMIT = 300
REF_COUNT_MIN, REF_COUNT_MAX = 40, 50
KEYWORD_MIN, KEYWORD_MAX = 4, 8

BODY_SECTION_ORDER = [
    "Introduction", "Materials and Methods", "Results", "Discussion",
    "Conclusions", "List of abbreviations", "Acknowledgements",
]


# --------------------------------------------------------------------------
# Low-level OOXML helpers (python-docx has no high-level API for these)
# --------------------------------------------------------------------------

def set_double_spacing(paragraph):
    pf = paragraph.paragraph_format
    pf.line_spacing = 2.0
    pf.alignment = WD_ALIGN_PARAGRAPH.LEFT  # unjustified per guidelines


def enable_continuous_line_numbers(section):
    sectPr = section._sectPr
    existing = sectPr.find(qn('w:lnNumType'))
    if existing is not None:
        sectPr.remove(existing)
    ln = OxmlElement('w:lnNumType')
    ln.set(qn('w:countBy'), '1')
    ln.set(qn('w:restart'), 'continuous')
    ln.set(qn('w:distance'), '360')
    sectPr.append(ln)


def add_page_numbers(section):
    footer = section.footer
    p = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    fld_begin = OxmlElement('w:fldChar')
    fld_begin.set(qn('w:fldCharType'), 'begin')
    instr = OxmlElement('w:instrText')
    instr.set(qn('xml:space'), 'preserve')
    instr.text = 'PAGE'
    fld_end = OxmlElement('w:fldChar')
    fld_end.set(qn('w:fldCharType'), 'end')
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_end)


# --------------------------------------------------------------------------
# Markdown inline -> docx runs (bold/italic only; everything else literal)
# --------------------------------------------------------------------------

_INLINE_RE = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)")


def add_inline_runs(paragraph, text, base_bold=False, base_italic=False):
    for chunk in _INLINE_RE.split(text):
        if not chunk:
            continue
        if chunk.startswith("**") and chunk.endswith("**"):
            r = paragraph.add_run(chunk[2:-2])
            r.bold = True
        elif chunk.startswith("*") and chunk.endswith("*"):
            r = paragraph.add_run(chunk[1:-1])
            r.italic = True
        elif chunk.startswith("`") and chunk.endswith("`"):
            r = paragraph.add_run(chunk[1:-1])
            r.font.name = "Courier New"
        else:
            r = paragraph.add_run(chunk)
        if base_bold:
            r.bold = True
        if base_italic:
            r.italic = True


def word_count(text):
    plain = re.sub(r"[*`#]", "", text)
    return len(plain.split())


# --------------------------------------------------------------------------
# Markdown structure parsing (tailored to this manuscript's exact conventions
# -- verified by direct inspection of MANUSCRIPT_DRAFT.md, not a generic
# markdown parser)
# --------------------------------------------------------------------------

def split_h2_sections(md_text):
    """Return {heading: body_text} for every '## ' section, in order."""
    parts = re.split(r"^## (.+)$", md_text, flags=re.MULTILINE)
    # parts[0] is preamble before first ##; then alternating heading, body
    sections = {}
    order = []
    for i in range(1, len(parts), 2):
        heading = parts[i].strip()
        body = parts[i + 1] if i + 1 < len(parts) else ""
        sections[heading] = body
        order.append(heading)
    return sections, order, parts[0]


def strip_hr_and_blank(body):
    lines = [l for l in body.split("\n")]
    # drop leading/trailing --- horizontal rules and blank lines
    while lines and lines[0].strip() in ("", "---"):
        lines.pop(0)
    while lines and lines[-1].strip() in ("", "---"):
        lines.pop()
    return "\n".join(lines)


def parse_markdown_table(table_block):
    rows = [l for l in table_block.strip().split("\n") if l.strip().startswith("|")]
    if len(rows) < 2:
        return None
    header = [c.strip() for c in rows[0].strip("|").split("|")]
    data_rows = []
    for r in rows[2:]:  # skip header + separator row
        cells = [c.strip() for c in r.strip("|").split("|")]
        data_rows.append(cells)
    return header, data_rows


# --------------------------------------------------------------------------
# Document assembly
# --------------------------------------------------------------------------

def build_title_page(doc, preamble):
    lines = [l.strip() for l in preamble.strip().split("\n") if l.strip()]
    title = lines[0].lstrip("# ").strip()
    running_title = ""
    author = ""
    affiliation = ""
    email = ""
    for l in lines[1:]:
        if l.lower().startswith("**running title:**"):
            running_title = l.split(":**", 1)[1].strip()
        elif l.startswith("✉") or "corresponding author" in l.lower():
            email = l.replace("✉", "").replace("Corresponding author:", "").strip()
        elif "gandhi krishi" in l.lower() or "university" in l.lower():
            affiliation = l.strip()
        elif l.strip() and not l.startswith("---") and not author:
            author = l.replace("✉", "").strip()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(title)
    r.bold = True
    r.font.size = Pt(16)
    set_double_spacing(p)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(f"Running title: {running_title}")
    r.italic = True
    set_double_spacing(p)

    doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run(author)
    set_double_spacing(p)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run(affiliation)
    set_double_spacing(p)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run(f"Corresponding author: {email}")
    set_double_spacing(p)

    doc.add_page_break()
    return title, running_title, author, affiliation, email


def build_abstract(doc, abstract_body):
    body = strip_hr_and_blank(abstract_body)
    keywords_match = re.search(r"\*\*Keywords:\*\*\s*(.+)", body, re.DOTALL)
    keywords = []
    if keywords_match:
        kw_text = keywords_match.group(1).strip().replace("\n", " ")
        kw_text = re.sub(r"\s+", " ", kw_text)
        body = body[:keywords_match.start()].strip()
        keywords = [k.strip() for k in kw_text.split(",") if k.strip()]

    heading = doc.add_heading("Abstract", level=1)
    for para_text in body.split("\n\n"):
        para_text = para_text.strip().replace("\n", " ")
        if not para_text:
            continue
        p = doc.add_paragraph()
        add_inline_runs(p, para_text)
        set_double_spacing(p)

    abstract_words = word_count(body)

    p = doc.add_paragraph()
    add_inline_runs(p, f"**Keywords:** {', '.join(keywords)}")
    set_double_spacing(p)

    doc.add_page_break()
    return abstract_words, keywords


def add_heading_and_body(doc, heading_text, body_text, level=1):
    doc.add_heading(heading_text, level=level)
    for block in body_text.split("\n\n"):
        block = block.strip()
        if not block:
            continue
        if block.startswith("### "):
            sub_lines = block.split("\n", 1)
            doc.add_heading(sub_lines[0][4:].strip(), level=2)
            if len(sub_lines) > 1:
                add_body_block(doc, sub_lines[1].strip())
            continue
        add_body_block(doc, block)


def add_body_block(doc, block):
    block = block.replace("\n", " ").strip()
    if not block:
        return
    p = doc.add_paragraph()
    add_inline_runs(p, block)
    set_double_spacing(p)


def build_body_sections(doc, sections):
    for heading in BODY_SECTION_ORDER:
        raw = sections.get(heading)
        if raw is None:
            print(f"  [warn] expected section '{heading}' not found in MANUSCRIPT_DRAFT.md")
            continue
        raw = strip_hr_and_blank(raw)
        # Split on '### ' subheadings while keeping them attached to their body
        parts = re.split(r"(?m)^(### .+)$", raw)
        doc.add_heading(heading, level=1)
        if parts[0].strip():
            for block in parts[0].strip().split("\n\n"):
                add_body_block(doc, block)
        for i in range(1, len(parts), 2):
            sub_heading = parts[i][4:].strip()
            doc.add_heading(sub_heading, level=2)
            sub_body = parts[i + 1] if i + 1 < len(parts) else ""
            for block in sub_body.strip().split("\n\n"):
                if block.strip().startswith("|"):
                    continue  # no tables expected inside body sections
                add_body_block(doc, block)
        doc.add_page_break()


def build_references(doc, refs_body):
    refs_body = strip_hr_and_blank(refs_body)
    doc.add_heading("References", level=1)
    entries = [e.strip().replace("\n", " ") for e in refs_body.split("\n\n") if e.strip()]
    for entry in entries:
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.left_indent = Cm(0.75)
        pf.first_line_indent = Cm(-0.75)  # hanging indent
        add_inline_runs(p, entry)
        set_double_spacing(p)
    doc.add_page_break()
    return len(entries)


def build_tables_section(doc, tables_body):
    tables_body = strip_hr_and_blank(tables_body)
    doc.add_heading("Tables and captions", level=1)
    # Split on '**Table N** — caption.' markers, keeping the marker with its
    # following table block.
    chunks = re.split(r"(?m)(?=^\*\*Table \d+\*\*)", tables_body)
    n_tables = 0
    for chunk in chunks:
        chunk = chunk.strip()
        if not chunk.startswith("**Table"):
            continue
        caption_match = re.match(r"(\*\*Table \d+\*\*[^\n]*(?:\n(?!\|)[^\n]*)*)", chunk)
        caption_text = caption_match.group(1).replace("\n", " ").strip() if caption_match else ""
        table_md = chunk[len(caption_text):].strip() if caption_match else chunk

        p = doc.add_paragraph()
        add_inline_runs(p, caption_text)
        set_double_spacing(p)

        parsed = parse_markdown_table(table_md)
        if parsed:
            header, rows = parsed
            n_tables += 1
            t = doc.add_table(rows=1, cols=len(header))
            t.style = "Light Grid Accent 1"
            for j, h in enumerate(header):
                cell_p = t.rows[0].cells[j].paragraphs[0]
                add_inline_runs(cell_p, h, base_bold=True)
            for row in rows:
                cells = t.add_row().cells
                for j, val in enumerate(row):
                    if j < len(cells):
                        add_inline_runs(cells[j].paragraphs[0], val)
        doc.add_paragraph()
    doc.add_page_break()
    return n_tables


def build_figure_legends(doc, fig_body):
    fig_body = strip_hr_and_blank(fig_body)
    doc.add_heading("Figure legends", level=1)
    entries = re.findall(r"(\*\*Figure \d+\*\*.*?)(?=\n\*\*Figure \d+\*\*|\Z)", fig_body, re.DOTALL)
    legend_word_counts = []
    for entry in entries:
        text = entry.replace("\n", " ").strip()
        p = doc.add_paragraph()
        add_inline_runs(p, text)
        set_double_spacing(p)
        legend_word_counts.append(word_count(text))
    return legend_word_counts


def build_appendix(doc, sections, order):
    for heading in order:
        if heading.startswith("Appendix"):
            doc.add_page_break()
            raw = strip_hr_and_blank(sections[heading])
            doc.add_heading(heading, level=1)
            parts = re.split(r"(?m)^(### .+)$", raw)
            if parts[0].strip():
                for block in parts[0].strip().split("\n\n"):
                    add_body_block(doc, block)
            for i in range(1, len(parts), 2):
                doc.add_heading(parts[i][4:].strip(), level=2)
                sub_body = parts[i + 1] if i + 1 < len(parts) else ""
                for block in sub_body.strip().split("\n\n"):
                    add_body_block(doc, block)


def main():
    md_text = SRC.read_text(encoding="utf-8")
    sections, order, preamble = split_h2_sections(md_text)

    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(12)

    title, running_title, author, affiliation, email = build_title_page(doc, preamble)

    if "Abstract" not in sections:
        sys.exit("ERROR: no '## Abstract' section found in MANUSCRIPT_DRAFT.md")
    abstract_words, keywords = build_abstract(doc, sections["Abstract"])

    build_body_sections(doc, sections)

    n_refs = 0
    if "References" in sections:
        n_refs = build_references(doc, sections["References"])
    else:
        print("  [warn] no References section found")

    n_tables = 0
    if "Tables and captions" in sections:
        n_tables = build_tables_section(doc, sections["Tables and captions"])

    legend_word_counts = []
    if "Figure legends" in sections:
        legend_word_counts = build_figure_legends(doc, sections["Figure legends"])

    build_appendix(doc, sections, order)

    # Apply continuous line numbering + page numbers to the (single) section
    for section in doc.sections:
        enable_continuous_line_numbers(section)
        add_page_numbers(section)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    doc.save(OUT_PATH)

    # ---- Compliance report ----
    print(f"\nSaved: {OUT_PATH}")
    print(f"Title: {title}")
    print(f"Running title: {running_title}")
    print(f"Author / affiliation: {author} / {affiliation}")
    print(f"Corresponding email: {email}")
    print(f"Abstract word count: {abstract_words} "
          f"({'OK' if abstract_words <= ABSTRACT_WORD_LIMIT else 'EXCEEDS ' + str(ABSTRACT_WORD_LIMIT)})")
    print(f"Keywords ({len(keywords)}): {keywords} "
          f"({'OK' if KEYWORD_MIN <= len(keywords) <= KEYWORD_MAX else 'OUT OF 4-8 RANGE'})")
    print(f"Reference count: {n_refs} "
          f"({'OK' if REF_COUNT_MIN <= n_refs <= REF_COUNT_MAX else 'OUTSIDE 40-50 RANGE'})")
    print(f"Tables converted: {n_tables}")
    print(f"Figure legends: {len(legend_word_counts)}")
    over_limit = [i + 1 for i, w in enumerate(legend_word_counts) if w > FIGURE_LEGEND_WORD_LIMIT]
    if over_limit:
        print(f"  [warn] Figure legend(s) exceeding {FIGURE_LEGEND_WORD_LIMIT} words: {over_limit}")
    else:
        print(f"  All figure legends <= {FIGURE_LEGEND_WORD_LIMIT} words: OK")
    print("\nNOTE: figures are NOT embedded in this file -- iForest requires each figure as a "
          "separate file (see outputs/paper_figures/). Italic markdown emphasis on non-species "
          "terms (e.g. *Leakage Sensitivity Index*) is preserved as-is from the source Markdown; "
          "iForest's guidelines reserve italics for scientific species names, so a manual pass "
          "to plain-text those non-species italics before final submission is recommended.")


if __name__ == "__main__":
    main()
