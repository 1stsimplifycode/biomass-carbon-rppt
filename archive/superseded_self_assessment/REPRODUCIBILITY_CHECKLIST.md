# Reproducibility Checklist

All items must be checked before journal submission.

## Code and Environment
- [x] All random seeds fixed (seed=42 throughout)
- [x] requirements.txt specifies minimum versions
- [x] environment.yml provides conda environment
- [ ] requirements.lock with exact pinned versions (run: pip freeze > requirements.lock)
- [x] No hardcoded file paths (all paths from config)
- [x] One-click pipeline (gkvk_pipeline.bat)

## Data
- [x] ESRI World Imagery tiles downloaded and cached locally
- [x] Input GeoTIFF documented (4488x4516 px, 0.30 m GSD, EPSG:32643)
- [x] Tile metadata (tile_meta.json) stored with all parameters
- [ ] Imagery acquisition date (contact ESRI or use WMS GetCapabilities)
- [x] All intermediate outputs saved as .npy files

## Configuration
- [x] All pipeline parameters in configs/gkvk_config.yaml
- [x] No magic numbers in script code
- [x] Allometric parameters with references in config
- [ ] Config version hash added to outputs

## Outputs
- [x] GeoTIFF carbon density map (LZW compressed, CRS-tagged, IPCC CF tagged)
- [x] GeoJSON crown export (10,483 features, all attributes)
- [x] JSON reports (per-run with all metrics)
- [x] 300 DPI publication figure (gkvk_isprs_results.png)
- [x] Supplementary figures (crown distribution, allometric curves, density map)
- [ ] Statistical validation report cross-referenced in main report

## Documentation
- [x] REVIEWER_REPORT.md — hostile reviewer perspective
- [x] NOVELTY_REVIEW.md — contribution assessment
- [x] DATASET_REVIEW.md — data quality assessment
- [x] SEGMENTATION_BENCHMARK.md — crown delineation evaluation
- [x] SPECIES_BENCHMARK.md — classification evaluation
- [x] BIOMASS_BENCHMARK.md — regression evaluation
- [x] CARBON_EVALUATION.md — carbon stock assessment
- [x] GENERALIZATION_REPORT.md — transferability assessment
- [x] UNCERTAINTY_REPORT.md — uncertainty framework
- [x] STATISTICAL_VALIDATION.md — statistical tests
- [x] REPRODUCIBILITY_REPORT.md — reproducibility framework
- [x] ASI_RESEARCH_ASSESSMENT.md — national lab standards
- [x] RESOLUTION_VALIDATION.md — GSD verification
- [x] LITERATURE_GAP_ANALYSIS.md — prior art
- [x] FINAL_Q1_ASSESSMENT.md — overall scorecard
- [x] PAPER_OUTLINE.md — manuscript structure
- [x] FIGURE_PLAN.md — publication figures
- [x] TABLE_PLAN.md — publication tables
- [x] THREATS_TO_VALIDITY.md — limitations
- [x] NOVELTY_STATEMENT.md — contribution claims

## For Actual Submission (beyond current scope)
- [ ] 100 manually annotated reference crowns (QGIS)
- [ ] 50 GPS-tagged trees with species identification
- [ ] 5+ trees with measured DBH
- [ ] Sentinel-2 NIR imagery for same period
- [ ] Multi-temporal analysis (dry + monsoon)
- [ ] SAM/GeoSAM comparison
- [ ] requirements.lock with exact package versions
