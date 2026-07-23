# Vendored-code provenance

This directory contains QGIS-independent, pure-Python code adapted from the
parent repository (biomass_carbon_estimation) so the plugin can run without
the repository being cloned or pip-installed (it has no packaging metadata as
of this vendoring). Vendored at parent-repo commit `27ab51edccaf713dd1aade58eea52e9043e28dec`
plus the working-tree changes made in the same session that added this plugin
(WS1/WS2 manuscript-formatting and gap-closure work, and a one-line bugfix to
`src/evaluation/leakage_metrics.py`'s undefined-`logger` reference -- see that
file's commit history).

| File | Source | Fidelity |
|---|---|---|
| `leakage_metrics.py` | `src/evaluation/leakage_metrics.py` | Byte-identical (plus the vendoring-note docstring addition at the top). This is the highest-stakes file -- do not hand-edit; change the source and re-copy. |
| `spectral_bank.py` | `src/features/spectral_bank.py` | Trimmed: kept `compute_vegetation_indices`, `compute_color_spaces`, `compute_gabor_bank`, `_extract_rgb`, and the `_safe_ratio`/`_to_float32`/`_norm01` helpers. Deliberately dropped: `compute_all`, `fit_pca`/`compute_pca`, `compute_log_pyramid`, `compute_morphological`, `compute_gradient_pyramid`, `extract_crown_features`, `_selftest` -- none are in the manuscript's 51-feature `multimodal_features_v3.npz` set. **Do not "restore" these on a future sync** -- their omission is intentional, not an oversight. |
| `feature_extraction.py` | `scripts/extract_multimodal_features.py::extract_crown_patch_features` | Adapted: operates on an already-sliced patch (raster I/O moved to `adapters/raster_adapter.py`); reproduces the manuscript's 51-column order by construction (alphabetical key sort reproducing the documented cs/gabor/geom/rgb/vi blocks) rather than hard-coded indices. `json_exg_mean` is approximated from `vi_ExG_mean` -- see that file's docstring for why. |
| `geometry.py` | New (not vendored) | Crown geometry computed from polygon vertices directly (the plugin's crowns come from a user-supplied vector layer, not a raster mask). `major_axis_m`/`minor_axis_m` use a minimum-area-bounding-rectangle proxy, not skimage's ellipse-equivalent second-moment axes -- see the module's `MAJOR_MINOR_AXIS_NOTE`. |
| `allometry.py` | New (not vendored) | Real pantropical Jucker et al. (2017) equation only (a=-1.803, b=0.976), from `MANUSCRIPT_DRAFT.md` Table 7. Deliberately does NOT include `src/carbon/conversion.py::SPECIES_ALLOMETRY` (site-calibrated, provenance disclosed as unverified in the manuscript) -- see module docstring. |
| `interpretation.py` | `src/evaluation/leakage_metrics.py::print_diagnostic_report` | Verdict thresholds (0.90/0.60/0.30/0.0) extracted into pure functions; the source only ever printed to stdout. |
| `figures.py` | `scripts/generate_paper_figures.py` (`fig3_scatter`, `fig6_baseline_decomposition`, `fig7_proxy_map`) | Parameterized for in-memory arrays instead of the manuscript's hard-coded GKVK data/groups. The other six manuscript figures (multi-model bootstrap, cross-site, multi-correction sweep) are out of scope -- they need data a single on-demand plugin run does not have. |

## Drift check

Before each plugin release, run `qgis_plugin/scripts/sync_vendored_core.py`
(dev-only, not shipped in the distributed zip) to diff `leakage_metrics.py`
and the vendored subset of `spectral_bank.py` against their `src/` originals
and flag any unintended divergence. `qgis_plugin/tests/test_core_leakage_metrics.py`
adapts `tests/test_leakage_metrics.py`'s cases against the vendored copy as a
second, automated layer of the same check.
