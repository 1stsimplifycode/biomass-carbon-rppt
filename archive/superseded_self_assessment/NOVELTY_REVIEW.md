# Novelty Review — Category 1: Scientific Novelty

**Score: 6.5 / 10**  
*(Justification below. A score above 9 requires evidence that no prior publication has done this combination.)*

---

## 1.1 Methodological Novelty

### What this work does:
- Full end-to-end pipeline: VHR imagery acquisition → radiometric preprocessing → individual tree crown delineation → species classification → allometric biomass → carbon stock → uncertainty propagation
- Gaussian scale-space (Li et al. 2012) + marker-controlled watershed applied to 0.30 m optical imagery
- 60-D texture+geometry feature vector (LBP + GLCM + HSV + VI) for species classification
- Self-supervised pseudo-label RF classifier (no field labels needed)
- Monte Carlo uncertainty propagation over 4 uncertainty sources

### What is genuinely novel:
1. **Combined novelty:** End-to-end pipeline at 0.30 m GSD for tropical horticultural campus in India — no prior paper covers this specific combination
2. **Self-supervised pseudo-label species classifier:** Using geometry+texture to generate training labels for the RF without field labels is novel for Indian campus trees
3. **Sub-0.3 m operational pipeline:** Most published VHR carbon work uses 0.5–1 m imagery; 0.30 m native GSD improves crown delineation quality

### What is NOT novel (prior art exists):
1. **Li et al. (2012) watershed algorithm:** Direct implementation of published method, not a modification
2. **LBP + GLCM features:** Standard texture features used since 2002
3. **Jucker et al. (2017) allometry:** Direct application of published equations
4. **IPCC CF=0.47:** Standard coefficient, no novelty
5. **Monte Carlo carbon uncertainty:** Standard technique (IPCC Tier 2 methodology)

### Score justification:
- The combination at this specific site/resolution/species mix has not been published: +3
- Pseudo-label self-training for tropical species without field labels: +2
- Direct implementation of published algorithms without extension: -2
- No novel segmentation algorithm: -1
- No deep learning (CNNs, ViT, SAM) which would be expected in 2025+: -1.5

---

## 1.2 Theoretical Novelty

**Score contribution: Low**

No new theoretical development. The pipeline applies established:
- Scale-space theory (Lindeberg 1998)
- Watershed segmentation theory
- Pantropical allometry (Jucker 2017)
- IPCC carbon accounting framework

To raise to 9+, would need: new allometric relationship calibrated for GKVK trees, or novel uncertainty decomposition framework, or scale-space extension for optical vs. LiDAR.

---

## 1.3 Geospatial Novelty

**Score contribution: Medium**

- UTM Zone 43N (EPSG:32643) correctly used — not novel
- 25 m carbon density grid output — standard practice
- **Novel aspect:** GKVK Bengaluru has not been studied in this manner in the literature

---

## 1.4 Ecological Novelty

**Score contribution: Medium-Low**

- Species at GKVK (mango, coconut palm, jackfruit, neem) are common but their carbon stocks from VHR imagery have not been published for Bengaluru
- The campus-level carbon inventory (3,300 MgC across 182 ha) provides baseline for carbon monitoring
- **Gap:** No validation against ground-measured trees — limits ecological credibility

---

## 1.5 Practical Novelty

**Score contribution: High**

- Reproducible, open-source pipeline using freely accessible imagery (ESRI World Imagery, no API key)
- Applicable to any horticultural campus or managed forest in India
- Batch processing framework for multiple sites
- GeoJSON export compatible with QGIS/ArcGIS

---

## Comparison with Prior Work

| Paper | Method | GSD | Validation | Novelty vs this work |
|-------|--------|-----|-----------|---------------------|
| Dalponte et al. (2016) | LiDAR CHM + watershed | 1 m | Field data | Higher scientific rigor |
| Breidenbach & Astrup (2012) | ALS | 0.5 m | 50 plots | We: optical only, no LiDAR cost |
| Mohan et al. (2021) | UAV CHM | 0.05 m | Manual | We: satellite, much wider area |
| Zhen et al. (2016) | Marker watershed | 0.5 m | Manual | We: 0.30 m, full carbon pipeline |
| Fassnacht et al. (2016) | RF species | Various | Field | We: no field labels needed |

---

## How to Reach Score 9+

Required additions:
1. Novel allometric calibration for South Indian managed trees (requires field data)
2. Foundation model integration (e.g., Segment Anything Model for crown delineation)
3. Temporal analysis (multi-date carbon stock change detection)
4. Uncertainty decomposition attributing variance to each source (allometric, classification, segmentation)
5. Comparison against LiDAR-based reference at a subset area

**Realistic path to 7.5:** Add foundation-model-assisted segmentation (SAM/GeoSAM) and demonstrate statistically significant improvement over watershed baseline at the subset with reference crowns.
