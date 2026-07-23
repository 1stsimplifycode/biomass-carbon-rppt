# Exact Changes Required Before Submission

Concrete, actionable items — not general advice. Updated 2026-07-07 to reflect the
current manuscript state; most items from the original list are now resolved.

## Blocking — RESOLVED

1. **Author names and affiliations — RESOLVED.** MANUSCRIPT_DRAFT.md header now reads
   "Anindya Gupta, Gandhi Krishi Vigyana Kendra (GKVK), University of Agricultural
   Sciences, Bengaluru, India."
2. **Repository URL — RESOLVED.** Public repository created and pushed:
   github.com/1stsimplifycode/biomass-carbon-rppt. Referenced in the manuscript's
   "Code and data availability" (Materials and Methods) and Acknowledgements.
3. **LICENSE file — RESOLVED.** MIT `LICENSE` added at repository root, matching
   README.md's existing claim.
4. **Acknowledgements section — RESOLVED.** States "No external funding was received
   for this work," plus a pointer to the repository and license.
5. **Verify reference (Pearl, Causality, 2nd edn, 2009) — RESOLVED.** Title, edition,
   publisher, and ISBN (978-0-521-89560-6) cross-checked against publisher/bookseller
   records; a pre-existing comma error in the title was corrected to match the
   publisher's actual title.
6. **ReforesTree tabular validation — RESOLVED 2026-07-03.** Real tabular data (~22 MB
   via `remotezip`) downloaded rather than the full 7.5 GB archive; manuscript Table 4
   reports the real ReforesTree row. **Further resolved 2026-07-07:** the
   imagery/Gabor-texture portion (then an open decision) was also completed — two
   independent ReforesTree sites (n=100, n=82) were downloaded and tested, reported in
   manuscript Table 5 ("The Gabor mechanism does not generalize to sites with weak
   allometric tautology," Results and Discussion). Four of ReforesTree's six sites
   remain untested at the imagery level; this is now a disclosed limitation, not an
   undecided blocking item.

## Required for the specific target journal chosen

7. **Target venue changed to iForest — Biogeosciences and Forestry (Diamond Open
   Access, no fee to authors or readers), not the Ecological Indicators/Informatics
   shortlist this section originally discussed.** See
   JOURNAL_SUITABILITY_ANALYSIS.md's own update note for why (that shortlist is
   entirely APC-based, which conflicts with the actual Diamond OA requirement). No
   additional blocking experiments are required for iForest specifically: it does not
   require multi-site validation for a single-primary-site applied/diagnostic study,
   unlike ISPRS JPRS/IEEE TGRS (item 8 below, now moot unless the target changes again).
   The manuscript itself has also been rewritten to comply with iForest's actual author
   guidelines (abstract ≤350 words, author-year citations, standard section structure) —
   this was a real, separate compliance gap, now closed.
8. **If a future submission instead targets ISPRS Open Journal, ISPRS JPRS, or IEEE
   TGRS:** a full imagery-based multi-site (not just two-site) RPPT replication would
   likely still be expected per the original journal suitability analysis — the current
   two-site, n=182 real Gabor test narrows but does not close this gap for those
   specific venues. Not applicable to the current iForest target.

## Packaging / reproducibility — RESOLVED

9. **`requirements-lock.txt` — RESOLVED.** Generated via `pip freeze` and committed;
   `requirements-manuscript.txt` (a minimal, verified-sufficient subset) was also added
   and confirmed to work in a genuinely fresh virtual environment.
10. **Duplicate OpenCV install — RESOLVED.** Root-caused (having both `opencv-python`
    and `opencv-python-headless` installed together corrupts the shared `cv2` native
    module — verified directly, not assumed); standardized on `opencv-python-headless`
    (no script in this repository uses a GUI window) and pinned in `requirements.txt`.
11. **Crown-detection determinism — RESOLVED.** `run_gkvk_isprs.py` run twice on the
    same input imagery produced n=10,483 crowns identically both times. Reported in the
    manuscript's "Code and data availability."

## Content cleanup — RESOLVED

12. **Quarantine `outputs/reforestree/*.json` (synthetic) — RESOLVED**, already marked
    with `outputs/reforestree/README_SYNTHETIC_NOT_USED.md`; confirmed excluded from
    the manuscript's evidence base.
13. **Audit the ~60 other markdown files in this repository — RESOLVED.** 59 files
    (BREAKTHROUGH_DISCOVERY.md, ELITE_Q1_MASTER_ASSESSMENT.md, and similar
    earlier-iteration self-assessment documents, per an independent audit's
    classification of what is and is not current evidence) were moved to
    `archive/superseded_self_assessment/` with a README explaining why, rather than
    left at the repository root where they could be mistaken for current claims.
14. **`REPRODUCIBILITY_CHECKLIST.md` vs. `REPRODUCIBILITY_RPPT_PAPER.md` overlap —
    still open.** These two documents coexist; `REPRODUCIBILITY_RPPT_PAPER.md` and the
    newer `REPRODUCE.md` (the actual tested, current reproduction path) are
    authoritative for this paper's claims. `REPRODUCIBILITY_CHECKLIST.md` was not
    updated in this revision and may still reference the broader, unrelated 8-month
    pipeline project. Low priority: it is not linked from the manuscript.

## Q1-upgrade items — status update

15. **Embed figures for actual submission — not yet done, applies at final formatting
    stage.** `outputs/paper_figures/*.png` are referenced by filename in the
    manuscript's "Figure captions" section but not embedded inline — standard for a
    Markdown working manuscript; the actual submission (per iForest's specific
    template/format for the chosen submission route) will need each PNG embedded or
    attached per their file-submission instructions (text and each figure as separate
    files, per iForest's author guidelines).
16. **Verify NEON/Zanne data redistribution licensing before final release — still
    open.** `outputs/external_neon/field.rda` is redistributed by a third party
    (weecology/NeonTreeEvaluation_package); its license was not independently
    re-verified this revision.
17. **Clustered-variance/pseudoreplication correction, species-level wood density,
    residual normality test — still open, now carried as disclosed limitations rather
    than an undecided item.** The manuscript's Limitations section (Results and
    Discussion) states reported confidence intervals and p-values should be read as a
    lower bound on true uncertainty, addressing this directly rather than leaving it
    implicit.
18. **Journal target in manuscript header — RESOLVED, updated to iForest.** See item 7.
