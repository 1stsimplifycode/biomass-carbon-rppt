# destruction_test.json — orphaned artifact, not manuscript evidence

`destruction_test.json` in this directory is **not cited anywhere in
`MANUSCRIPT_DRAFT.md`** (verified by direct search this session). Its generating
script could not be located anywhere in this repository — none of the ~50 scripts
in `scripts/` write to this filename. All `rmse_kg` fields are `NaN` (a likely
un-inverted log-space RMSE bug in whatever produced it), and its `full_58` R²
(0.9944) does not match the ~0.998–0.9999 reported for nominally the same
"all-features" configuration in `leakage_diagnostics_rf.json`/
`extended_diagnostics.json`, suggesting a different, unrecorded train/test
protocol.

**Resolution:** since this file is not part of the manuscript's evidence, it is
not being regenerated. It is kept in place, clearly labeled, for provenance/audit
purposes only (an earlier exploratory ablation, not a current or citable result).
Do not cite any value from this file.
