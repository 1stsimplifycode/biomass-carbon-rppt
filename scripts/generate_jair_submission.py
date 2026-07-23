"""
Convert MANUSCRIPT_DRAFT_JAIR.md into a JAIR-formatted LaTeX submission using
JAIR's REAL official template (downloaded 2026-07-15 from
https://www.jair.org/index.php/jair/libraryFiles/downloadPublic/6 --
"JAIR Author Kit" -> JAIR_Example_Template/, confirmed current as of the
class file's own version string "jair}[2025/08/15 JAIR class extending
acmart]"). This replaces an earlier draft of this script that guessed at a
generic acmart configuration before the real Author Kit could be fetched;
this version is verified against the actual class/style files, which are
vendored into outputs/submission/jair/ alongside this script's output
(jair.cls, acmart.cls, acmauthoryear.bbx/.cbx, acmdatamodel.dbx).

MANUSCRIPT_DRAFT_JAIR.md is a derived variant of the authoritative
MANUSCRIPT_DRAFT.md (the iForest manuscript): same content, plus a "Related
work" subsection and a "General formulation (beyond crown-level AGB)"
subsection added for JAIR's methodological-contribution scope expectations.

*** SEQUENTIAL SUBMISSION ONLY *** -- see outputs/submission/jair/README.md.
JAIR explicitly prohibits simultaneous submission/review elsewhere (six-month
ban for violations). This package is a backup for use only if/after the
iForest submission does not proceed.

*** Confirmed facts from the real Author Kit (not guessed) ***
  - \\documentclass[manuscript, screen, review]{jair} for submission/review;
    change to \\documentclass[]{jair} only for the final camera-ready version.
  - Bibliography MUST use BibLaTeX (backend=biber, style=acmauthoryear,
    datamodel=acmdatamodel), not classic BibTeX \\bibliography/thebibliography.
    Real entries are in main.bib (scripts/generate_jair_bib.py).
  - \\setcopyright{cc} (JAIR is CC BY) is required in every article.
  - "Do not include ACM CCS Concepts or Keywords" -- explicit instruction in
    the template; no \\keywords{} command is emitted here.
  - Acknowledgements use the \\begin{acks}...\\end{acks} environment, not a
    numbered/unnumbered \\section.
  - Table captions go ABOVE the table (already how build_tables() works);
    figure captions go BELOW the figure, and every figure needs a
    \\Description{} (accessibility text) distinct from its caption.
  - A "Reproducibility Checklist for JAIR" section is REQUIRED as the final
    appendix (verbatim question set from the template, reproduced with
    honest, project-specific answers by this script -- see
    REPRODUCIBILITY_CHECKLIST_ANSWERS below).
  - Appendix sections are lettered, not numbered (standard \\appendix
    behaviour).

*** Still unverified / needs your own check before actually submitting ***
  - \\acmDOI / \\acmVolume / \\acmArticle / \\acmMonth / \\acmYear / \\JAIRAE /
    \\JAIRTrack are editor-assigned production metadata (the example template
    fills them with placeholder/example values) -- left out here as
    submission-stage fields with sensible class defaults, not fabricated.
  - The three 150-word OJS submission-form survey questions (importance to
    AI researchers / relationship to prior JAIR papers / previous
    publication status) are answered in outputs/submission/jair/README.md,
    not in this LaTeX file -- they're asked by the submission website, not
    the template.

*** Compilation ***
Requires biber (not classic bibtex) as the bibliography backend, invoked via
your LaTeX toolchain's usual build sequence (xelatex/pdflatex -> biber ->
xelatex/pdflatex x2) or a one-shot latexmk. Uses XeLaTeX-friendly Unicode
throughout (see body text) -- acmart itself supports both pdfLaTeX and
XeLaTeX/LuaLaTeX; prefer XeLaTeX given the manuscript's literal Unicode
characters (R², α, β, −, — etc., not LaTeX math markup). NOT compiled locally
in this session (no LaTeX distribution installed, and disk space too
constrained to install one) -- use Overleaf or a local install with headroom.

Usage: python scripts/generate_jair_submission.py
Output: outputs/submission/jair/main.tex
"""
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "MANUSCRIPT_DRAFT_JAIR.md"
OUT_DIR = ROOT / "outputs" / "submission" / "jair"
OUT_PATH = OUT_DIR / "main.tex"
FIGURES_SRC_DIR = ROOT / "outputs" / "paper_figures"
FIGURES_OUT_DIR = OUT_DIR / "figures"

BODY_SECTION_ORDER = [
    "Introduction", "Materials and Methods", "Results", "Discussion",
    "Conclusions", "List of abbreviations",
]

# Figure filename stem -> (JAIR-required) short alt-text description, distinct
# from the in-manuscript caption per the template's requirement ("should not
# repeat the figure caption"). Composed from this project's own knowledge of
# each figure's actual content (scripts/generate_paper_figures.py), not
# fabricated -- these are structural/data descriptions of real generated plots.
FIGURE_DESCRIPTIONS = {
    "fig1_rppt_workflow": (
        "Flow diagram with five boxes connected by arrows: crown geometry, "
        "allometric equation, AGB label, OLS regression producing residuals, "
        "and parallel raw/residual model evaluation feeding into the "
        "Leakage Sensitivity Index formula shown in a highlighted box."
    ),
    "fig2_leakage_taxonomy": (
        "A central circle labeled target leakage connects to four satellite "
        "circles labeled spatial leakage, allometric leakage, annotation "
        "leakage, and shortcut learning, each in a different color, showing "
        "RPPT's position within this taxonomy."
    ),
    "fig3_raw_vs_residual_scatter": (
        "A two-by-two grid of scatter plots: top row shows true versus "
        "predicted log(AGB) for Gabor (left) and vegetation-index ensemble "
        "(right); bottom row shows true versus predicted allometric residual "
        "for the same two feature groups, each with a red dashed 1:1 "
        "reference line and reported R-squared value."
    ),
    "fig4_lsi_comparison": (
        "Grouped bar chart with error bars: x-axis lists seven feature "
        "groups, five colored bars per group represent Ridge, Elastic Net, "
        "Random Forest, XGBoost, and LightGBM Leakage Sensitivity Index "
        "values with 95 percent bootstrap confidence intervals, y-axis "
        "clipped to minus three to three."
    ),
    "fig5_cross_site_validation": (
        "Bar chart with four bars, one per dataset (GKVK, NEON all sites, "
        "NEON Guanica, ReforesTree), each labeled with its sample size and "
        "R-squared value between the crown-size measure and the AGB label, "
        "showing a sharp decline from GKVK to the three independent datasets."
    ),
    "fig6_allometric_baseline_decomposition": (
        "Two side-by-side panels: (a) scatter plot of log crown area versus "
        "log AGB with a red OLS fit line and reported R-squared; (b) "
        "histogram of the allometric residual distribution centered near "
        "zero with reported standard deviation."
    ),
    "fig7_feature_space_proxy_map": (
        "Scatter plot with Proxy Dependence Score on the x-axis (clipped to "
        "0-2) and Residual Biological Information Score on the y-axis; "
        "points colored by feature group (Gabor variants, vegetation-index "
        "ensemble, geometry, RGB, colour-space) cluster near high-PDS/"
        "low-RBIS, with a dashed vertical reference line at PDS=0.80 and one "
        "highlighted star marker for the originally flagged feature."
    ),
    "fig8_gabor_generalization": (
        "Two side-by-side panels: (a) bar chart of Gabor R-squared-raw and "
        "R-squared-resid at GKVK versus four ReforesTree site/kernel "
        "combinations, all four negative; (b) bar chart comparing median "
        "crown diameter at GKVK versus both ReforesTree sites, showing "
        "GKVK's crowns are roughly three to four times larger."
    ),
    "fig9_vi_ensemble_corrections": (
        "A two-by-two grid of panels, each a bar chart of the "
        "vegetation-index ensemble's Leakage Sensitivity Index by model "
        "family: (a) full sample with mixed signs across models; (b) "
        "non-mango subgroup; (c) species-aware baseline; (d) real-Jucker "
        "relabeled AGB -- panels (b) through (d) all converge near LSI=1 for "
        "every model family, unlike the mixed pattern in (a)."
    ),
}

# Verbatim question text from the real JAIR Author Kit's
# "Reproducibility Checklist for JAIR" appendix section, with honest,
# project-specific answers (not fabricated -- each answer reflects this
# repository's actual, verifiable state: REPRODUCE.md, tests/, LICENSE,
# requirements-lock.txt, the Limitations section of the manuscript itself).
REPRODUCIBILITY_CHECKLIST_TEX = r"""
\subsection*{All articles:}
\begin{enumerate}
    \item All claims investigated in this work are clearly stated. [yes]
    \item Clear explanations are given how the work reported substantiates the claims. [yes]
    \item Limitations or technical assumptions are stated clearly and explicitly. [yes --- see Discussion, "Limitations", which is unusually extensive by design: every quantitative result is explicitly scoped as evidence about geometry-independence, not biological validity, given no field-measured ground truth exists in this dataset.]
    \item Conceptual outlines and/or pseudo-code descriptions of the AI methods introduced in this work are provided, and important implementation details are discussed. [yes --- Materials and Methods, "The Residual Predictive Power Test" and "General formulation (beyond crown-level AGB)" give the full metric definitions in general notation; Appendix 1 gives a step-by-step practitioner checklist.]
    \item Motivation is provided for all design choices, including algorithms, implementation choices, parameters, data sets and experimental protocols beyond metrics. [yes]
\end{enumerate}

\subsection*{Articles containing theoretical contributions:}
Does this paper make theoretical contributions? [no]

This paper's contribution is an empirical diagnostic methodology (the RPPT protocol and its four metrics) validated on real data, not a theorem-and-proof-style theoretical contribution; the "General formulation" subsection states the method generally but does not claim formal theoretical results requiring proof. This subsection is therefore not applicable.

\subsection*{Articles reporting on computational experiments:}
Does this paper include computational experiments? [yes]

\begin{enumerate}
    \item All source code required for conducting experiments is included in an online appendix or will be made publicly available upon publication of the paper. The online appendix follows best practices for source code readability and documentation as well as for long-term accessibility. [yes --- github.com/1stsimplifycode/biomass-carbon-rppt, MIT License, with \texttt{REPRODUCE.md} documenting the exact command sequence used to regenerate every table and figure.]
    \item The source code comes with a license that allows free usage for reproducibility purposes. [yes --- MIT License.]
    \item The source code comes with a license that allows free usage for research purposes in general. [yes --- MIT License.]
    \item Raw, unaggregated data from all experiments is included in an online appendix or will be made publicly available upon publication of the paper. The online appendix follows best practices for long-term accessibility. [partially --- the derived 51-feature crown dataset, all labels, and generated reports/figures are released; the source ESRI World Imagery basemap is not redistributable under its terms of use and must be independently re-acquired using the provided tile coordinates (Materials and Methods, "Code and data availability").]
    \item The unaggregated data comes with a license that allows free usage for reproducibility purposes. [yes --- MIT License for released derived data; the source imagery's own ESRI terms govern re-acquisition, disclosed above.]
    \item The unaggregated data comes with a license that allows free usage for research purposes in general. [yes, for released derived data --- see above.]
    \item If an algorithm depends on randomness, then the method used for generating random numbers and for setting seeds is described in a way sufficient to allow replication of results. [yes --- Materials and Methods, "Code and data availability": \texttt{KFold(shuffle=True, random\_state=42)}, \texttt{numpy.random.default\_rng(seed=42)} for bootstrap/permutation, \texttt{random\_state=42} for all models.]
    \item The execution environment for experiments, the computing infrastructure (hardware and software) used for running them, is described, including GPU/CPU makes and models; amount of memory (cache and RAM); make and version of operating system; names and versions of relevant software libraries and frameworks. [partially --- exact package versions are pinned (\texttt{requirements-lock.txt}) and the diagnostic core's minimal dependency set is documented (\texttt{requirements-manuscript.txt}); specific CPU/RAM hardware specifications are not separately reported, since none of the reported results are runtime-sensitive claims.]
    \item The evaluation metrics used in experiments are clearly explained and their choice is explicitly motivated. [yes --- Materials and Methods defines PDS, RBIS, LSI, and GRI with explicit motivation for each.]
    \item The number of algorithm runs used to compute each result is reported. [yes --- 5-fold cross-validation throughout; 1,000 bootstrap resamples for confidence intervals; 999 permutations for significance tests; all stated explicitly wherever used.]
    \item Reported results have not been ``cherry-picked'' by silently ignoring unsuccessful or unsatisfactory experiments. [yes --- the paper explicitly documents and retracts its own earlier single-baseline, single-subgroup reading of the vegetation-index ensemble once a more complete check reversed it (Discussion, "An apparent model-family-dependent `genuine signal' was itself an annotation-leakage and baseline-specification artifact"), rather than omitting that reversal.]
    \item Analysis of results goes beyond single-dimensional summaries of performance (e.g., average, median) to include measures of variation, confidence, or other distributional information. [yes --- 95\% bootstrap confidence intervals and permutation-test p-values are reported throughout, not point estimates alone.]
    \item All (hyper-) parameter settings for the algorithms/methods used in experiments have been reported, along with the rationale or method for determining them. [yes --- Materials and Methods states every model's hyperparameters (e.g., Ridge $\alpha$=1.0, Random Forest 200 trees, XGBoost/LightGBM depth 6).]
    \item The number and range of (hyper-) parameter settings explored prior to conducting final experiments have been indicated, along with the effort spent on (hyper-) parameter optimisation. [NA --- this paper's five model families use standard/default-adjacent hyperparameters rather than a tuned search, since the claims concern whether a diagnostic conclusion is stable across model families, not which model achieves best predictive performance.]
    \item Appropriately chosen statistical hypothesis tests are used to establish statistical significance in the presence of noise effects. [yes --- permutation significance tests (999 resamples) with Benjamini-Hochberg false discovery rate correction across the four tests central to the paper's claims; a formal normality check (Anderson-Darling, Shapiro-Wilk) on the allometric baseline residual is also reported and disclosed as a caveat on interval width (Discussion, "Limitations").]
\end{enumerate}

\subsection*{Articles using data sets:}
Does this work rely on one or more data sets (possibly obtained from a benchmark generator or similar software artifact)? [yes]

\begin{enumerate}
    \item All newly introduced data sets are included in an online appendix or will be made publicly available upon publication of the paper. The online appendix follows best practices for long-term accessibility with a license that allows free usage for research purposes. [yes --- the derived 51-feature GKVK crown dataset (this paper's own newly introduced data) is released under MIT License in the linked repository.]
    \item The newly introduced data set comes with a license that allows free usage for reproducibility purposes. [yes --- MIT License.]
    \item The newly introduced data set comes with a license that allows free usage for research purposes in general. [yes --- MIT License.]
    \item All data sets drawn from the literature or other public sources (potentially including authors' own previously published work) are accompanied by appropriate citations. [yes --- NEON (redistributed via Weinstein et al. 2021) and ReforesTree (Reiersen et al. 2022) are both cited at first use.]
    \item All data sets drawn from the existing literature (potentially including authors' own previously published work) are publicly available. [yes --- NEON's Woody Plant Vegetation Structure product and the ReforesTree Zenodo archive (record 6813783, CC BY 4.0) are both public.]
    \item All new data sets and data sets that are not publicly available are described in detail, including relevant statistics, the data collection process and annotation process if relevant. [yes --- Materials and Methods, "Study site and imagery" and "Crown detection and feature extraction" describe acquisition, detection, and feature-extraction in detail; the source ESRI basemap imagery itself is not independently redistributable (disclosed above), but the full derived feature/label dataset is.]
    \item All methods used for preprocessing, augmenting, batching or splitting data sets (e.g., in the context of hold-out or cross-validation) are described in detail. [yes --- 5-fold shuffled cross-validation, spatially blocked cross-validation as a robustness check, and subgroup-exclusion splits are all described in Materials and Methods, "Robustness checks."]
\end{enumerate}

\subsection*{Explanations on any of the answers above (optional):}
The "partially" answers above (raw unaggregated source imagery availability; hardware
specification detail) are explained inline next to each item rather than repeated here;
neither affects the reproducibility of this paper's actual reported numbers, both of
which are computed from the released derived feature matrix, not from re-running image
acquisition or being hardware-timing-sensitive.
"""


# --------------------------------------------------------------------------
# Markdown structure parsing (same conventions as generate_iforest_submission.py)
# --------------------------------------------------------------------------

def strip_provenance_comment(md_text):
    return re.sub(r"^<!--.*?-->\s*", "", md_text, count=1, flags=re.DOTALL)


def split_h2_sections(md_text):
    parts = re.split(r"^## (.+)$", md_text, flags=re.MULTILINE)
    sections, order = {}, []
    for i in range(1, len(parts), 2):
        heading = parts[i].strip()
        body = parts[i + 1] if i + 1 < len(parts) else ""
        sections[heading] = body
        order.append(heading)
    return sections, order, parts[0]


def strip_hr_and_blank(body):
    lines = body.split("\n")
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
    data_rows = [[c.strip() for c in r.strip("|").split("|")] for r in rows[2:]]
    return header, data_rows


# --------------------------------------------------------------------------
# LaTeX escaping and inline markdown -> LaTeX
# --------------------------------------------------------------------------

_LATEX_SPECIAL = {
    "\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#",
    "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}
_LATEX_SPECIAL_RE = re.compile("|".join(re.escape(k) for k in _LATEX_SPECIAL))


def latex_escape(text: str) -> str:
    return _LATEX_SPECIAL_RE.sub(lambda m: _LATEX_SPECIAL[m.group(0)], text)


_INLINE_RE = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)")


def inline_to_latex(text: str) -> str:
    out = []
    for chunk in _INLINE_RE.split(text):
        if not chunk:
            continue
        if chunk.startswith("**") and chunk.endswith("**"):
            out.append(r"\textbf{" + latex_escape(chunk[2:-2]) + "}")
        elif chunk.startswith("*") and chunk.endswith("*"):
            out.append(r"\textit{" + latex_escape(chunk[1:-1]) + "}")
        elif chunk.startswith("`") and chunk.endswith("`"):
            out.append(r"\texttt{" + latex_escape(chunk[1:-1]) + "}")
        else:
            out.append(latex_escape(chunk))
    return "".join(out)


def word_count(text):
    plain = re.sub(r"[*`#]", "", text)
    return len(plain.split())


# --------------------------------------------------------------------------
# Document assembly
# --------------------------------------------------------------------------

def build_preamble_and_title(preamble):
    lines = [l.strip() for l in preamble.strip().split("\n") if l.strip()]
    title = lines[0].lstrip("# ").strip()
    running_title, author, affiliation, email = "", "", "", ""
    for l in lines[1:]:
        if l.lower().startswith("**running title:**"):
            running_title = l.split(":**", 1)[1].strip()
        elif l.startswith("✉") or "corresponding author" in l.lower():
            email = l.replace("✉", "").replace("Corresponding author:", "").strip()
        elif "gandhi krishi" in l.lower() or "university" in l.lower():
            affiliation = l.strip()
        elif l.strip() and not l.startswith("---") and not author:
            author = l.replace("✉", "").strip()
    return title, running_title, author, affiliation, email


def build_abstract(abstract_body):
    """Strips the Keywords line entirely -- JAIR: 'Do not include ACM CCS
    Concepts or Keywords'."""
    body = strip_hr_and_blank(abstract_body)
    keywords_match = re.search(r"\*\*Keywords:\*\*\s*(.+)", body, re.DOTALL)
    if keywords_match:
        body = body[:keywords_match.start()].strip()
    abstract_words = word_count(body)
    paras = [inline_to_latex(p.replace("\n", " ")) for p in body.split("\n\n") if p.strip()]
    tex = "\\begin{abstract}\n" + "\n\n".join(paras) + "\n\\end{abstract}\n"
    return tex, abstract_words


def block_to_latex(block):
    block = block.replace("\n", " ").strip()
    if not block:
        return ""
    return inline_to_latex(block) + "\n"


def section_body_to_latex(raw, sub_cmd="subsection"):
    raw = strip_hr_and_blank(raw)
    parts = re.split(r"(?m)^(### .+)$", raw)
    out = []
    if parts[0].strip():
        for block in parts[0].strip().split("\n\n"):
            t = block_to_latex(block)
            if t:
                out.append(t)
    for i in range(1, len(parts), 2):
        sub_heading = parts[i][4:].strip()
        out.append(f"\\{sub_cmd}{{{latex_escape(sub_heading)}}}\n")
        sub_body = parts[i + 1] if i + 1 < len(parts) else ""
        for block in sub_body.strip().split("\n\n"):
            if block.strip().startswith("|"):
                continue
            t = block_to_latex(block)
            if t:
                out.append(t)
    return "\n".join(out)


def build_body_sections(sections):
    """Acknowledgements is handled separately (acks environment, not a
    \\section) -- see build_acks()."""
    out = []
    for heading in BODY_SECTION_ORDER:
        raw = sections.get(heading)
        if raw is None:
            print(f"  [warn] expected section '{heading}' not found")
            continue
        out.append(f"\\section{{{latex_escape(heading)}}}\n")
        out.append(section_body_to_latex(raw))
    return "\n".join(out)


def build_acks(sections):
    raw = sections.get("Acknowledgements")
    if raw is None:
        return ""
    body = strip_hr_and_blank(raw)
    paras = [inline_to_latex(p.replace("\n", " ")) for p in body.split("\n\n") if p.strip()]
    return "\\begin{acks}\n" + "\n\n".join(paras) + "\n\\end{acks}\n"


def build_tables(tables_body):
    tables_body = strip_hr_and_blank(tables_body)
    chunks = re.split(r"(?m)(?=^\*\*Table \d+\*\*)", tables_body)
    out, n_tables = [], 0
    for chunk in chunks:
        chunk = chunk.strip()
        if not chunk.startswith("**Table"):
            continue
        caption_match = re.match(r"(\*\*Table \d+\*\*[^\n]*(?:\n(?!\|)[^\n]*)*)", chunk)
        caption_text = caption_match.group(1).replace("\n", " ").strip() if caption_match else ""
        caption_clean = re.sub(r"^\*\*Table \d+\*\*\s*[—-]?\s*", "", caption_text)
        table_md = chunk[len(caption_text):].strip() if caption_match else chunk

        parsed = parse_markdown_table(table_md)
        if not parsed:
            continue
        header, rows = parsed
        n_tables += 1
        ncols = len(header)
        colspec = "l" * ncols
        # Caption ABOVE the table + label, per JAIR/acmart convention.
        out.append("\\begin{table}[htbp]")
        out.append(f"\\caption{{{inline_to_latex(caption_clean)}}}")
        out.append(f"\\label{{tab:{n_tables}}}")
        out.append(f"\\begin{{tabular}}{{{colspec}}}")
        out.append("\\toprule")
        out.append(" & ".join(inline_to_latex(h) for h in header) + r" \\")
        out.append("\\midrule")
        for row in rows:
            cells = [inline_to_latex(c) for c in row]
            while len(cells) < ncols:
                cells.append("")
            out.append(" & ".join(cells[:ncols]) + r" \\")
        out.append("\\bottomrule")
        out.append("\\end{tabular}")
        out.append("\\end{table}")
        out.append("")
    return "\n".join(out), n_tables


def copy_figures():
    """Copy vector PDF figures (preferred, from the iForest submission
    build) into outputs/submission/jair/figures/, falling back to PNG if a
    PDF isn't present."""
    FIGURES_OUT_DIR.mkdir(parents=True, exist_ok=True)
    pdf_src_dir = ROOT / "outputs" / "submission" / "iforest" / "figures"
    copied = {}
    for stem in FIGURE_DESCRIPTIONS:
        pdf_src = pdf_src_dir / f"{stem}.pdf"
        png_src = FIGURES_SRC_DIR / f"{stem}.png"
        if pdf_src.exists():
            dest = FIGURES_OUT_DIR / f"{stem}.pdf"
            shutil.copy(pdf_src, dest)
            copied[stem] = dest.stem
        elif png_src.exists():
            dest = FIGURES_OUT_DIR / f"{stem}.png"
            shutil.copy(png_src, dest)
            copied[stem] = dest.stem
        else:
            print(f"  [warn] figure source not found for {stem}")
    return copied


def build_figures(fig_body, copied_figures):
    """Embeds each figure via \\includegraphics with a caption (below the
    figure, per the template) and a required \\Description{} distinct from
    the caption."""
    fig_body = strip_hr_and_blank(fig_body)
    entries = re.findall(r"\*\*Figure (\d+)\*\*(.*?)(?=\n\*\*Figure \d+\*\*|\Z)", fig_body, re.DOTALL)
    stems_in_order = list(FIGURE_DESCRIPTIONS.keys())
    out, n_figs = [], 0
    for num, caption in entries:
        idx = int(num) - 1
        if idx >= len(stems_in_order):
            continue
        stem = stems_in_order[idx]
        if stem not in copied_figures:
            continue
        n_figs += 1
        caption_tex = inline_to_latex(caption.replace("\n", " ").strip())
        description = FIGURE_DESCRIPTIONS[stem]
        out.append("\\begin{figure}[htbp]")
        out.append(f"  \\centering")
        out.append(f"  \\includegraphics[width=0.85\\linewidth]{{figures/{stem}}}")
        out.append(f"  \\caption{{{caption_tex}}}")
        out.append(f"  \\label{{fig:{num}}}")
        out.append(f"  \\Description{{{description}}}")
        out.append("\\end{figure}")
        out.append("")
    return "\n".join(out), n_figs


def build_appendix(sections, order):
    out = []
    for heading in order:
        if heading.startswith("Appendix"):
            out.append(f"\\section{{{latex_escape(heading)}}}\n")
            out.append(section_body_to_latex(sections[heading], sub_cmd="subsection"))
    out.append("\\section{Reproducibility Checklist for JAIR}\n")
    out.append("Select the answers that apply to your research -- one per item.\n")
    out.append(REPRODUCIBILITY_CHECKLIST_TEX)
    return "\n".join(out)


PREAMBLE_TEMPLATE = r"""% Generated by scripts/generate_jair_submission.py -- see that file's
% docstring for what's confirmed against the real JAIR Author Kit vs. still
% needing your own verification.
\documentclass[manuscript, screen, review]{{jair}}

\setcopyright{{cc}}

\RequirePackage[
  datamodel=acmdatamodel,
  style=acmauthoryear,
  backend=biber,
  giveninits=true,
  uniquename=init
  ]{{biblatex}}
\renewcommand*{{\bibopenbracket}}{{(}}
\renewcommand*{{\bibclosebracket}}{{)}}
\addbibresource{{main.bib}}

\begin{{document}}

\title[{running_title}]{{{title}}}

\author{{{author}}}
\email{{{email}}}
\affiliation{{%
  \institution{{{institution}}}
  \city{{{city}}}
  \country{{{country}}}
}}
\renewcommand{{\shortauthors}}{{{short_authors}}}

{abstract}

\maketitle

"""


def split_affiliation(affiliation: str):
    """'Gandhi Krishi Vigyana Kendra (GKVK), University of Agricultural
    Sciences, Bengaluru, India' -> (institution, city, country)."""
    parts = [p.strip() for p in affiliation.split(",")]
    if len(parts) >= 3:
        country = parts[-1]
        city = parts[-2]
        institution = ", ".join(parts[:-2])
    else:
        institution, city, country = affiliation, "", ""
    return institution, city, country


def main():
    if not SRC.exists():
        sys.exit(f"ERROR: {SRC} not found -- run the JAIR manuscript build step first.")
    md_text = strip_provenance_comment(SRC.read_text(encoding="utf-8"))
    sections, order, preamble = split_h2_sections(md_text)

    title, running_title, author, affiliation, email = build_preamble_and_title(preamble)
    institution, city, country = split_affiliation(affiliation)
    short_authors = author.split()[-1] if author else author

    if "Abstract" not in sections:
        sys.exit("ERROR: no '## Abstract' section found")
    abstract_tex, abstract_words = build_abstract(sections["Abstract"])

    body_tex = build_body_sections(sections)
    acks_tex = build_acks(sections)

    tables_tex, n_tables = "", 0
    if "Tables and captions" in sections:
        tables_tex, n_tables = build_tables(sections["Tables and captions"])

    copied_figures = copy_figures()
    figs_tex, n_figs = "", 0
    if "Figure legends" in sections:
        figs_tex, n_figs = build_figures(sections["Figure legends"], copied_figures)

    appendix_tex = build_appendix(sections, order)

    n_refs = 0
    bib_path = OUT_DIR / "main.bib"
    if bib_path.exists():
        n_refs = bib_path.read_text(encoding="utf-8").count("\n@")

    preamble_tex = PREAMBLE_TEMPLATE.format(
        title=latex_escape(title),
        running_title=latex_escape(running_title),
        author=latex_escape(author),
        email=latex_escape(email),
        institution=latex_escape(institution),
        city=latex_escape(city),
        country=latex_escape(country),
        short_authors=latex_escape(short_authors),
        abstract=abstract_tex,
    )

    full_tex = (
        preamble_tex
        + body_tex + "\n"
        + tables_tex + "\n"
        + figs_tex + "\n"
        + acks_tex + "\n"
        + "\\nocite{*}\n"
        + "\\printbibliography\n\n"
        + "\\appendix\n"
        + appendix_tex + "\n"
        + "\\end{document}\n"
    )

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(full_tex, encoding="utf-8")

    print(f"\nSaved: {OUT_PATH}")
    print(f"Title: {title}")
    print(f"Author / affiliation: {author} / institution={institution!r} city={city!r} country={country!r}")
    print(f"Abstract word count: {abstract_words} (Keywords section deliberately omitted -- JAIR: no CCS/keywords)")
    print(f"Reference count (main.bib): {n_refs}")
    print(f"Tables converted: {n_tables}")
    print(f"Figures embedded: {n_figs}/{len(FIGURE_DESCRIPTIONS)} (copied from "
          f"outputs/submission/iforest/figures/ or outputs/paper_figures/ into "
          f"outputs/submission/jair/figures/)")
    print("\nNOT locally compiled -- see this script's docstring and "
          "outputs/submission/jair/README.md for the compile steps (needs biber, "
          "not classic bibtex) and the items still needing your own verification "
          "against the live Author Kit before actual submission.")


if __name__ == "__main__":
    main()
