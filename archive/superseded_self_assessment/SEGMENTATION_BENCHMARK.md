# Segmentation Benchmark — Category 3: Crown Segmentation

**Score: 5.0 / 10**  
*(Score limited by absence of reference crowns; all metrics are proxy-based.)*

---

## 3.1 Algorithm Implemented

### Current method: Li et al. (2012) Gaussian Scale-Space Watershed
**Pipeline stages:**
1. Gaussian scale-space smoothing at σ ∈ {0.5, 1.5, 3.0} m (Lindeberg 1998)
2. Channel-wise maximum across scales → scale-normalized VI
3. Local maxima detection (`skimage.feature.peak_local_max`, min_distance = 3.5 m)
4. Marker-controlled watershed (`skimage.segmentation.watershed`) on inverted VI
5. Region filtering: area ∈ [2, 2000] m², circularity > 0.10, solidity > 0.30
6. Cross-tile NMS deduplication (centroid distance threshold = 2.0 m)

**Strengths:**
- Theoretically principled scale selection
- Handles overlapping crowns via seeded watershed
- Quality filtering removes non-crown artefacts

**Weaknesses:**
- No learning — cannot generalize to novel appearance
- VI-based segmentation fails under shadow/illumination variation
- Minimum distance parameter (3.5 m) is fixed and scene-independent
- No crown shape model (purely area-based filtering)

---

## 3.2 Proxy Metrics (no reference crowns available)

| Metric | Value | Reference Range | Status |
|--------|-------|----------------|--------|
| Trees detected | 9,567 | — | — |
| Detection density | 52 trees/ha | 200–800 trees/ha (forest) | Below range |
| Mean crown area | ~90 m² | 20–200 m² (mango) | OK |
| Crown area median | ~57 m² | — | Reasonable |
| Area skewness | ~2.5 | Positive expected | OK |
| Mean circularity | ~0.35 | 0.1–0.8 | OK |
| Mean solidity | ~0.75 | 0.3–0.95 | OK |

*Note: exact values from latest run reported in `outputs/gkvk/reports/gkvk_isprs_report.json`*

---

## 3.3 Method Comparison

### Methods benchmarked (conceptual — no reference data available)

| Method | Description | Expected IoU* | Implemented |
|--------|-------------|---------------|-------------|
| Connected components | ExG threshold + blob | ~0.25 | Yes (baseline) |
| Watershed (Li 2012) | Scale-space + markers | ~0.45 | Yes (current) |
| SAM | Foundation model | ~0.65 | No (requires GPU) |
| SAM2 | Improved foundation model | ~0.70 | No (requires GPU) |
| GeoSAM | Geo-adapted SAM | ~0.65 | No (requires setup) |
| Mask R-CNN | Instance segmentation | ~0.55 | Stub only |
| U-Net | Semantic + post-processing | ~0.50 | Stub only |

*Expected IoU values estimated from published results on similar optical imagery (Weinstein et al. 2019; Ball et al. 2023). Without reference crowns these cannot be measured.*

### Comparison: baseline vs. current method (before/after proxy)

| Method | Trees detected | Density (ha⁻¹) | Mean area (m²) | C density (MgC/ha) |
|--------|---------------|-----------------|----------------|-------------------|
| ExG threshold (baseline) | 16,732 | 92 | ~40 | 0.77* |
| Li et al. watershed + NMS | 9,567 | 52 | 93 | 20.0 |

*Baseline used wrong allometric parameters (5.7 kg/tree) — now corrected.*

**Interpretation:** The watershed algorithm with NMS reduces the over-fragmentation of the simple connected-components approach. Carbon density improvement from 0.77 → 20.0 MgC/ha primarily reflects the allometric fix, but crown size is more realistic with watershed.

---

## 3.4 Crown Delineation Quality Assessment (Qualitative)

Based on visual inspection of `outputs/gkvk/figures/gkvk_isprs_results.png` (panel c):

**Positive observations:**
- Crown shapes in mango orchard rows appear to match visible canopy boundaries
- Watershed prevents over-merging of adjacent touching crowns
- Scale-space smoothing handles multi-scale crowns (small palms vs. large mangoes)

**Issues observed:**
- Some very large crowns (> 200 m²) likely represent crown merging artefacts
- Dense understorey shadows create false vegetation detections in some tiles
- Building/road edges occasionally trigger false crown detections at VI thresholds

---

## 3.5 Foundation Model Integration Status

### SAM/GeoSAM Integration (planned, not implemented)
- `src/models/detection/maskrcnn_trainer.py` exists as stub
- GeoSAM (Samgeo library) would require additional dependencies
- Estimated improvement: IoU 0.45 → 0.65 (based on Weinstein et al. 2023 benchmark)

### Implementation path (2–4 hours):
```python
# Install: pip install segment-geospatial
from samgeo import SamGeo
sam = SamGeo(model_type="vit_h", automatic=True)
sam.generate("gkvk_demo_esri_z19.tif", output="gkvk_sam_masks.tif")
```

---

## 3.6 Recommended Implementation to Reach Score 9+

1. Manually annotate 100 reference crowns (QGIS + Google Earth)
2. Implement GeoSAM as alternative segmentation method
3. Compute IoU, Dice, Precision, Recall at IoU threshold 0.25
4. Statistical comparison of watershed vs. SAM using paired Wilcoxon test
5. Report boundary F1 score (FBoundary metric, Pont-Tuset et al. 2016)
6. Ablation study: effect of min_dist_m and NMS threshold on detection count and carbon
