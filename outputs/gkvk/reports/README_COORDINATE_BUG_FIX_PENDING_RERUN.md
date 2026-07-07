# Coordinate bug fixed in code — affected outputs not yet regenerated

`scripts/run_gkvk_isprs.py` (lines ~627-641, pre-fix) indexed each crown's
tile-local `bbox_rc` directly into the *global* RGB mosaic array without adding
the tile offset, so `exg_mean` and the RGB/texture patch used for species-feature
extraction sampled the wrong location in the mosaic for most crowns (see
`SCIENTIFIC_RECONCILIATION_REPORT.md`, Item B, for the full trace).

**Fixed in code** on 2026-07-07: the loop now derives the tile offset from
`global_row/col - centroid_r/c` (same pattern already used correctly in
`extract_multimodal_features.py`) and translates `bbox_rc` to global coordinates
before indexing.

**Not yet re-run.** The following existing files were generated with the
pre-fix code and should be treated as reduced-reliability until
`run_gkvk_isprs.py` is re-executed end-to-end and these are regenerated:

- `species_classification_benchmark.json`, `species_consistency_fix.json`,
  `species_failure_analysis.json`, `species_improvement.json`, `species_f1_metrics.json`
- `gkvk_crowns_isprs.json` / `.geojson`'s `exg_mean` field and any feature derived
  from it (including `json_exg_mean` in `multimodal_features_v3.npz` and
  `leakage_diagnostics.json`'s `json_exg` group)

**Does not affect:** the manuscript's central claims. The mango-annotation-leakage
finding (RBIS 0.243 → 0.000 on mango-subgroup exclusion) is independently
supported by the subgroup-exclusion experiment regardless of whether `exg_mean`
is spatially accurate — see reconciliation report Item B for why the bug
*explains* rather than undermines that finding. Geometry-only results (crown
area, diameter, allometric baseline, total carbon stock) never touch `bbox_rc`
indexing into `rgb` and are unaffected.

**Action before submission:** re-run `run_gkvk_isprs.py` and downstream species
scripts, diff the regenerated JSON against the versions currently cited in the
manuscript, and update any cited spectral/texture species-classification number
accordingly (or keep the existing caveat if numbers are materially unchanged).
