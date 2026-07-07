# SUPERSEDED — DO NOT CITE

`gkvk_carbon_report.json` and `gkvk_crowns.json` in this directory were produced by
`scripts/run_gkvk_inference.py` (via `gkvk_full_pipeline.py`) on 2026-06-21, using an
allometric coefficient set for `SPECIES_ALLOMETRY["other"]` (`a≈-2.00, b≈0.88`) that
predates the recalibration applied in `src/carbon/conversion.py` on 2026-06-22 10:50
(current: `a=2.78, b=0.80`, tied to Pandey & Chaudhry 2008 and Singh et al. 2010 field
anchors). The pre-recalibration coefficients produced implausibly small biomass values
(total 84.9 MgC vs. the current, IPCC/literature-cross-validated 3,631.4 MgC) and are
**not reproducible from the current codebase**.

**Authoritative values** are in `gkvk_isprs_report.json` and `gkvk_crowns_isprs.json`
(produced by `scripts/run_gkvk_isprs.py`, current `SPECIES_ALLOMETRY` coefficients,
n=10,483 crowns, 0.3 m GSD): total carbon 3,631.4 MgC, mean density 21.99 MgC/ha over
182.41 ha, cross-validated against IPCC (2006) Table 4.7 and Singh et al. (2010). This
is the figure used throughout `MANUSCRIPT_DRAFT.md`.

Do not cite, quote, or reuse any value from `gkvk_carbon_report.json` or
`gkvk_crowns.json` as current evidence. Kept in place only for provenance/audit trail
(see `SCIENTIFIC_RECONCILIATION_REPORT.md`, Section A).
