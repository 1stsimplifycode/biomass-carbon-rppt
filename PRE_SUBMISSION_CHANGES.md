# Exact Changes Required Before Submission

Concrete, actionable items — not general advice. Ordered by blocking severity.

## Blocking (manuscript cannot be submitted without these)

1. **Author names and affiliations.** Currently `[Author names — to be added before
   submission]` in MANUSCRIPT_DRAFT.md header.
2. **Repository URL.** Referenced as `[repository URL]` — currently no public repository
   exists for this code. Must be created and made public (or archived, e.g., Zenodo DOI)
   before the manuscript's data/code availability claims are true.
3. **LICENSE file.** README.md claims MIT license; no LICENSE file exists at repository
   root (verified this session). Add one before claiming "open source" in the manuscript.
4. **Acknowledgements section.** Currently `[To be completed before submission.]`.
5. **Verify reference [21] (Pearl, Causality, 2nd ed., 2009).** This citation was not
   independently re-verified via search in this revision (unlike references [16]–[20],
   which were). Confirm edition, publisher, and year against the actual publication before
   submission — flagged inline in the manuscript's reference list itself as an author
   action item.
6. **[RESOLVED 2026-07-03] ReforesTree tabular validation.** Previously blocked on disk
   space; resolved by downloading only the real tabular data (~22 MB via `remotezip`,
   see MISSING_EXPERIMENTS_CHECKLIST.md item 1) rather than the full 7.5 GB archive.
   Table IV now reports a real ReforesTree row. **Remaining decision:** the
   imagery/Gabor-texture portion of RPPT is still untested at ReforesTree (Missing
   Experiments Checklist item 2) — decide whether to attempt a single-site orthomosaic
   download (~850 MB per site, feasible individually even though the full archive is
   not) before submission, or submit with this explicitly scoped as future work, per
   Section V-H's careful wording.

## Required for the specific target journal chosen

7. **If submitting to Ecological Indicators or Ecological Informatics** (recommended
   primary/backup targets per JOURNAL_SUITABILITY_ANALYSIS.md): no additional blocking
   experiments required beyond items 1–6; consider closing Missing Experiments Checklist
   item 4 (palm allometry literature citation) since biometrician-literate reviewers at
   these venues are likely to flag it (Reviewer 2 simulation, Major 2).
8. **If submitting to ISPRS Open Journal, ISPRS JPRS, or IEEE TGRS:** a full
   imagery-based second-site RPPT replication (Missing Experiments Checklist item 2) is
   not optional for these venues per the journal suitability analysis — the real
   ReforesTree *tabular* validation now in Table IV narrows but does not close this gap,
   since it does not include Gabor-texture or diagnostic-metric replication. Do not
   submit to these venues implying a full second-site replication has been completed.
9. **If submitting to Remote Sensing (MDPI):** no additional blocking items; this is
   currently the venue with the lowest additional-experiment burden.

## Packaging / reproducibility (not manuscript text, but claims depend on them)

10. **requirements.lock.** Generate via `pip freeze > requirements.lock` and commit — the
    exact versions used to produce every number in this revision are recorded in
    REPRODUCIBILITY_RPPT_PAPER.md, but the repository itself does not yet pin them.
11. **Resolve duplicate OpenCV install** (`opencv-python` and `opencv-python-headless` both
    present) before claiming a clean, reproducible environment.
12. **Confirm crown-detection determinism** (Missing Experiments Checklist item 7) — a
    basic "does re-running the pipeline reproduce the same 10,483 crowns" check that has
    not been performed.

## Content cleanup

13. **Remove or clearly quarantine `outputs/reforestree/*.json` (synthetic).** Already
    marked with `outputs/reforestree/README_SYNTHETIC_NOT_USED.md` this session; confirm
    these files are excluded from any code/data release accompanying the paper (e.g., via
    `.gitignore` or explicit exclusion from the release archive).
14. **Audit the ~60 other markdown files in this repository** (BREAKTHROUGH_DISCOVERY.md,
    ELITE_Q1_MASTER_ASSESSMENT.md, NEXT_GENERATION_PAPER.md, and similar) before any of
    them are shared alongside the manuscript. These were not reviewed for accuracy in this
    revision and were not used as a source for any claim in MANUSCRIPT_DRAFT.md — several
    file names suggest self-assessment documents from earlier iterations that may contain
    unverified or inflated claims. Do not attach them to a submission package without
    independent review; they were out of scope for this revision, which touched only the
    files listed in the Data/Code Availability section of REPRODUCIBILITY_RPPT_PAPER.md.
15. **Update `REPRODUCIBILITY_CHECKLIST.md`** (the pre-existing, broader-project checklist)
    to either point to `REPRODUCIBILITY_RPPT_PAPER.md` for this paper's specific claims, or
    remove overlapping/conflicting items — currently the two documents coexist and only
    the RPPT-paper-specific one was authored/verified this revision.

## Added in the Q1-upgrade (Phase 2) revision

16. **Embed the 7 figures for actual submission.** `outputs/paper_figures/*.png` are
    referenced by filename in the manuscript's "List of Figures" section but not
    embedded as inline image tags — fine for a Markdown working draft, but the actual
    submission (Word/LaTeX/PDF per journal template) must embed each PNG at the
    referenced location with its exact caption text.
17. **Verify NEON/Zanne data redistribution licensing before final release.**
    `outputs/external_neon/field.rda` is redistributed by a third party
    (weecology/NeonTreeEvaluation_package) under whatever license that repository
    states — check it explicitly before bundling this file in a code/data release
    (REPRODUCIBILITY_RPPT_PAPER.md flags this as unverified in detail).
18. **Decide whether to close Missing Experiments Checklist items 13-15** (clustered-
    variance/pseudoreplication correction, species-level wood density, residual
    normality test) before submission or carry them as disclosed limitations —
    Reviewer D's simulation (REVIEWER_SIMULATION_2026.md) treats item 13
    (pseudoreplication) as a plausible required-before-acceptance item at a
    statistics-literate venue, not merely a minor note.
19. **Update journal target in manuscript header if a different venue is chosen.**
    Currently set to Ecological Indicators (primary) / Ecological Informatics (backup)
    per JOURNAL_SUITABILITY_ANALYSIS.md's Q1-upgrade recommendation.
