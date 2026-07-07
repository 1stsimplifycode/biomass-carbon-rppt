# Figure Plan — Publication Package

All figures at 300 DPI, ISPRS double-column format (18 cm wide).

---

## Figure 1 — Study Site (2-panel)
- Panel (a): India map with Karnataka state highlighted → Bengaluru marked
- Panel (b): GKVK campus RGB overview at 0.30 m GSD with campus boundary
- Caption: "Study site: Gandhi Krishi Vigyana Kendra (GKVK), Bengaluru, Karnataka, India (13.07°N, 77.58°E). (a) Location map. (b) ESRI World Imagery at zoom-19 (0.30 m GSD, EPSG:32643)."
- **Status:** Needs India/Karnataka base map (matplotlib + shapefile)

## Figure 2 — Pipeline Overview (flowchart)
- Stage 0–12 as vertical flowchart with input/output thumbnails
- Caption: "End-to-end pipeline from VHR image acquisition to carbon GeoTIFF."
- **Status:** Can be created programmatically with matplotlib patches

## Figure 3 — Main Results (6-panel) — IMPLEMENTED
- (a) RGB composite with 50 m scale bar
- (b) Composite VI (ExG + GLI + NGRDI)
- (c) Watershed crown map (10,483 crowns)
- (d) Species classification scatter
- (e) Carbon density map (25 m grid)
- (f) Summary statistics table
- **Output:** `outputs/gkvk/figures/gkvk_isprs_results.png` ✓

## Figure 4 — Crown Size Distribution (2-panel)
- Panel (a): Crown area histogram by species (log-scale x-axis)
- Panel (b): Box plots of crown area per species
- Reference lines: literature mango (20–200 m²), palm (4–30 m²)
- **Status:** Can be generated from `gkvk_crowns_isprs.json`

## Figure 5 — Carbon Uncertainty (2-panel)
- Panel (a): MC probability density per species pool
- Panel (b): Tornado chart of sensitivity to allometric parameters
- **Status:** Can be generated from statistical validation output

## Figure 6 — Detection Density Map (spatial analysis)
- Spatial map of tree detection density at 100 m grid
- Shows spatial heterogeneity (orchards vs. roads vs. open areas)
- **Status:** Can be generated from crown centroids

---

## Supplementary Figures

## Figure S1 — Preprocessing QA
- Pre/post DOS-1 histogram per channel
- CLAHE effect visualization
- Shadow mask
- **Output:** `outputs/gkvk/figures/gkvk_preprocessing_qa.png` ✓

## Figure S2 — Crown Detection Detail
- Zoom to 3 representative areas: mango orchard, palm rows, mixed trees
- Shows crown boundaries overlaid on RGB
- **Status:** Needs implementation

## Figure S3 — Allometric Curves
- AGB vs. crown area curves for palm/mango/other
- With ±2 SE uncertainty bands
- Literature comparison points
- **Status:** Can be generated programmatically
