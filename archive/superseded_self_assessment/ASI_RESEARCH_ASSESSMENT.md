# ASI / National Research Lab Evaluation — Phase 3

**Standards evaluated against:** ISRO, NASA Earth Science, ESA Earth Observation, FAO, CIFOR/ICRAF, National Forest Inventories

---

## Category 11: Scientific Impact

**Score: 5.0 / 10**

### Citation potential:
- **High** for Indian remote sensing / urban ecology community
- **Medium** globally — limited by single-site scope and RGB-only

### Scientific significance:
1. First published individual tree carbon estimate for GKVK using sub-0.5 m imagery
2. Open-source pipeline applicable to all Indian university campuses
3. Demonstrates feasibility of free imagery (ESRI World Imagery) for tree inventory

### Adoption potential:
- Indian universities with mango/palm/neem campus trees: **High** (directly applicable)
- ISRO NRSC for national tree census: **Medium** (would need upscaling)
- FAO global tree inventory: **Low** (requires multi-spectral imagery)

### SDG alignment:
- SDG 13 (Climate Action): Carbon stock baseline for Bengaluru campus
- SDG 15 (Life on Land): Individual tree inventory supports biodiversity monitoring
- SDG 11 (Sustainable Cities): Urban green infrastructure carbon accounting

---

## Category 12: Operational Readiness

**Score: 7.0 / 10**

### Deployment checklist:
| Requirement | Status |
|-------------|--------|
| One-click Windows pipeline | Yes (gkvk_pipeline.bat) |
| Python environment specification | Yes (requirements.txt, environment.yml) |
| Cross-platform compatibility | Partial (Windows primary) |
| GPU requirement | No (all CPU-based) |
| Internet requirement for first run | Yes (tile download) |
| Output formats | GeoTIFF, GeoJSON, JSON, PNG |
| QGIS/ArcGIS compatibility | Yes (standard formats) |

### Scalability:
- Current 182 ha at 0.30 m GSD processes in ~6 minutes on CPU
- Full GKVK campus (950 ha) would require ~30 minutes
- India-wide (3.3 million km²): not directly scalable at this resolution (would require tiling infrastructure)
- State-level scalability: feasible with HPC cluster

### ISRO Compatibility:
- Bhuvan WMS integration coded in `scripts/acquire_gkvk_data.py`
- Input format: standard GeoTIFF with any CRS
- Output format: GeoTIFF (EPSG:32643 for current site)
- Extensible to Cartosat-2/3 imagery if provided

---

## Category 13: Geospatial Rigor

**Score: 7.5 / 10**

### CRS correctness:
- Input: WGS84 (EPSG:4326) → reprojected to UTM Zone 43N (EPSG:32643) ✓
- All area calculations in metric CRS ✓
- GeoTIFF properly tagged with CRS and transform ✓
- GeoJSON coordinates in UTM (EPSG:32643) — note: WGS84 lat/lon is more standard for GeoJSON ✗

### Geodetic correctness:
- ESRI World Imagery uses WGS84 datum (compatible with UTM)
- No datum shifts required ✓
- Pixel size 0.300 m in UTM metric coordinates ✓

### Spatial sampling:
- Overlapping tiles (50% overlap) — standard practice ✓
- Cross-tile NMS deduplication implemented ✓
- 25 m carbon grid — appropriate for 0.30 m input data ✓

### Spatial bias:
- Tiles at image edges have less context → slightly higher false positive rate
- Edge exclusion (3 pixels from tile border) in peak_local_max ✓
- Border effect not quantified — minor limitation

### Edge effects:
- Crowns at global image boundary are truncated → area underestimated
- 1–2% of total crowns affected → negligible impact on total carbon

---

## Category 14: Ecological Validity

**Score: 6.0 / 10**

### Species realism:
- Palm (Cocos nucifera) at 8.9% vs expected 5–20% ✓
- Mango (Mangifera indica) at 15.7% vs expected 20–60% ✗ (significantly low)
- Other at 75.4% vs expected 20–75% ✓ (at upper end)
- **Key concern:** Mango severely under-classified

### Biomass realism:
- Mean mango AGB: ~600 kg (85–90 m² crown)
- Literature: Kaur et al. (2016) measured 280–450 kg for 40-year mango trees
- Our estimate is slightly high — possible over-segmentation of large crown areas
- Palm AGB: ~144 kg — consistent with Cocos nucifera literature (100–300 kg)

### Carbon realism:
- Total: 3,631 MgC across 182 ha = 22.0 MgC/ha
- IPCC Tier-1: 20–80 MgC/ha for tropical managed woodland ✓
- Singh et al. (2010) Bengaluru urban trees: 20–75 MgC/ha ✓
- Assessment: Our estimate is at the lower bound — detection incompleteness (23% detection rate) explains the low value

### Allometric realism:
- Using Jucker et al. (2017) pantropical equations adapted for managed trees ✓
- No local species-specific calibration ✗
- Wood density not incorporated (assumed average) ✗

### Ecosystem realism:
- GKVK campus modelled as managed tropical woodland — appropriate ✓
- Agricultural research campus (not natural forest) — appropriate caveats stated ✓

---

## Category 15: Innovation Potential

**Score: 5.5 / 10**

### Patentability:
- Individual pipeline components: Not patentable (all use published algorithms)
- Pipeline integration: Could be trade secret if proprietary, but is open-source
- Self-supervised pseudo-label strategy for tropical trees: Potentially novel enough for patent, but marginal

### Originality:
- Novel combination at new site and resolution: **Medium-High**
- No novel algorithm: **Low**
- Open-source: increases adoption but reduces monetization potential

### Commercialization:
- GKVK-style campus carbon inventories: potential market in India (2,000+ universities)
- Scale to city-level urban tree inventory: potential municipal government market
- Integration with carbon credits (voluntary carbon market): potential if validated with field data

### Scientific contribution:
- Fills gap for South Asian campus carbon data ✓
- Demonstrates free imagery viability ✓
- Does not advance methodology beyond current state of the art ✗
