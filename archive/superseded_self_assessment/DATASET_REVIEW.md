# Dataset Review — Category 2: Dataset Quality

**Score: 5.5 / 10**  
*(Score is limited primarily by absence of field measurements and annotation data.)*

---

## 2.1 Image Quality

### ESRI World Imagery at zoom-19
- **Native GSD:** 0.298 m/px at 13°N latitude (verified: GeoTIFF transform = 0.30 m)
- **Image dimensions:** 4,488 × 4,516 pixels = 182.4 ha
- **Bit depth:** 8-bit per channel (RGB)
- **Bands available:** RGB only (no NIR, no SWIR)
- **Score:** 7/10 — sub-0.3 m GSD is excellent; RGB-only is the critical limitation

### Atmospheric correction applied:
- DOS-1 (Dark Object Subtraction, Chavez 1988) per-channel
- CLAHE contrast enhancement (Zuiderveld 1994) per-channel
- **Limitation:** DOS-1 assumes Rayleigh scattering; not validated for ESRI tiles which may already be colour-balanced by the provider. Applying DOS-1 to pre-corrected imagery could introduce artefacts.
- **Recommendation:** Test with and without DOS-1; compare vegetation index statistics

---

## 2.2 Resolution

| Metric | Value | Assessment |
|--------|-------|------------|
| Native GSD | 0.298 m/px | Excellent (< 0.3 m target) |
| Imagery source | ESRI World Imagery | Commercially captured (Maxar/DigitalGlobe) |
| Zoom level | 19 | Maximum practical for this service |
| Projection | UTM Zone 43N (EPSG:32643) | Correct for Bengaluru |
| Area covered | 182.41 ha | Adequate for pilot study |

**Score:** 9/10 — The 0.30 m GSD meets the < 0.5 m requirement for individual tree detection. Crown diameters as small as 2 m can theoretically be detected (~7 pixels), meeting ISPRS detection standards.

---

## 2.3 Temporal Coverage

**Score: 3/10 — Major weakness**

- **Acquisition date:** Unknown (ESRI World Imagery metadata not available for specific tile date)
- **Season:** Unknown — this is critical for tropical species where crown area varies ±15–30% between dry and wet season
- **Temporal uncertainty:** Not modelled in the pipeline
- **Recommendation:** Use Google Earth Engine to determine approximate acquisition date from Maxar metadata; add seasonal uncertainty (±15% crown area) to Monte Carlo propagation

---

## 2.4 Spatial Coverage

**Score: 6/10**

- Area covered: 182.41 ha (demo bbox: 1.2 × 1.1 km²)
- GKVK full campus: approximately 950 ha
- Demo covers main arboretum, mango blocks, and research farm (most tree-dense zone)
- Missing: eastern campus (coconut palm plantation), forestry section
- **Recommendation:** Process full campus bbox (W=77.563, S=13.054, E=77.602, N=13.087) for publication

---

## 2.5 Annotation Quality

**Score: 1/10 — Critical weakness**

- **Field measurements:** None (0 trees with measured diameter, height, or AGB)
- **Reference crowns:** None (0 manually digitized crown polygons)
- **Species labels:** None from ground truth — all labels are pseudo-labels from geometry rules
- **Impact:** Cannot compute IoU, Dice, precision, recall, or any species accuracy metric
- **What is available:**
  - Known species composition from campus knowledge (mango dominant, palm rows, mixed hardwoods)
  - IPCC carbon density reference range (20–80 MgC ha⁻¹)
  - Literature-based crown size ranges (mango 20–200 m², palm 4–30 m²)

### Minimum annotation requirements for Q1 publication:
1. **Crown delineation validation:** 100–200 manually digitized crowns (2–3 hours in QGIS from Google Earth high-res base)
2. **Species validation:** 50–100 GPS-tagged trees with species identification
3. **Biomass calibration:** 5–10 trees with measured DBH + species for allometric verification

---

## 2.6 Metadata Quality

**Score: 7/10**

- GeoTIFF: fully tagged with CRS (EPSG:32643), transform, description, allometry reference
- GeoJSON: per-crown attributes (area, species, AGB, carbon, circularity, solidity)
- tile_meta.json: GSD, EPSG, tile offsets, per-tile dimensions
- Carbon GeoTIFF: tagged with IPCC_CF, allometry reference
- **Missing:** Acquisition date, imagery provider version, cloud cover percentage

---

## 2.7 Summary Table

| Criterion | Score | Assessment |
|-----------|-------|------------|
| Image resolution | 9/10 | 0.30 m GSD — excellent |
| Radiometric quality | 6/10 | DOS-1 + CLAHE applied; date unknown |
| Temporal coverage | 3/10 | Single date; season unknown |
| Spatial coverage | 6/10 | 182 ha of 950 ha campus |
| Annotation/field data | 1/10 | None — critical gap |
| Metadata completeness | 7/10 | Good except acquisition date |
| **Overall** | **5.5/10** | |

---

## Path to Score 9+

1. Add acquisition date metadata (contact ESRI or check via Google Earth Engine)
2. Manually annotate 100–200 reference crowns in QGIS (high priority)
3. Conduct GPS field survey of 50 trees (species, DBH, height estimate)
4. Acquire Sentinel-2 imagery for same period (free, NIR available)
5. Process full 950 ha campus (not just 182 ha demo area)
6. Add multi-temporal analysis (at least dry season + monsoon)
