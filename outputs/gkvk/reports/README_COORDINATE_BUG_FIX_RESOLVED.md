# Coordinate bug: fixed in code and re-run (resolved)

`scripts/run_gkvk_isprs.py` (lines ~627-641, pre-fix) indexed each crown's
tile-local `bbox_rc` directly into the *global* RGB mosaic array without adding
the tile offset, so `exg_mean` and the RGB/texture patch used for species-feature
extraction sampled the wrong location in the mosaic for most crowns.

**Fixed in code on 2026-07-07:** the loop now derives the tile offset from
`global_row/col - centroid_r/c` (the same pattern already used correctly in
`extract_multimodal_features.py`) and translates `bbox_rc` to global coordinates
before indexing.

**Re-run completed the same day.** `gkvk_crowns_isprs.json`/`.geojson`,
`multimodal_features_v3.npz`, and `leakage_diagnostics_ridge.json` /
`leakage_diagnostics_rf.json` in this directory were regenerated end-to-end
after the fix; the manuscript's reported `json_exg_mean` values (RBIS=0.272,
full sample) are read from these post-fix files. Re-running the pipeline
changed which crowns receive the mango pseudo-label (1,642 → 1,905 crowns) and
correspondingly updated the annotation-leakage subgroup-exclusion numbers
reported in the manuscript.

**Not re-run, and not used by the manuscript:** `species_classification_benchmark.json`,
`species_consistency_fix.json`, `species_failure_analysis.json`,
`species_improvement.json`, `species_f1_metrics.json` still reflect the
pre-fix pipeline. These files support a species-classification benchmark that
is out of scope for the RPPT manuscript (no number from them is cited in
`MANUSCRIPT_DRAFT.md`); they should not be cited elsewhere without regenerating
them first.
