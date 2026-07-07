# Public Dataset Search
## Independently reproducible datasets for framework validation

**Date:** 2026-06-27
**Purpose:** Identify publicly available ITC biomass datasets compatible with the
Universal Leakage Framework. All candidates must be verifiably accessible, licensed
for research use, and contain the minimum required data (crown polygons + AGB labels).

---

## Minimum Requirements for Compatibility

| Requirement | Why needed | Alternative if missing |
|---|---|---|
| Crown polygons (shapefile or geojson) | Feature extraction per crown | Can generate from segmentation |
| Crown area or diameter | LFDT, allometric model, dominant variable | Computable from polygon |
| AGB labels (any type) | RPPT target variable | Can compute from field DBH + allometry |
| Co-registered imagery (RGB or MS) | Feature extraction | Alternative: use existing published features |
| n ≥ 500 crowns | Statistical power for RPPT | Lower n reduces sensitivity |

---

## Tier 1: Priority Datasets (ITC, AGB available, immediate usability)

### Dataset 1: ReforesTree (Reiersen et al. 2022)

**Citation:** Reiersen et al. (2022). "ReforesTree: A Dataset for Estimating Tropical
Forest Carbon Stock with Deep Learning and Aerial Imagery." NeurIPS Datasets and
Benchmarks Track.

**Access:** GitHub repository and Zenodo DOI
Repository: github.com/gyrrei/ReforesTree
Zenodo: doi.org/10.5281/zenodo.6813783
License: CC BY 4.0 (free for research use, attribution required)

**Dataset properties:**
| Property | Value |
|---|---|
| Location | Alto Napo, Tena, Ecuador (tropical agroforestry) |
| Area | ~61 hectares across 6 plots |
| n crowns | 4,664 individual tree annotations |
| Imagery | UAV RGB, ~3cm GSD |
| Crown polygons | Manual annotations (GeoJSON) |
| AGB labels | Field-measured DBH → Chave 2014 allometry with species-specific WD |
| Species | 10 species (cacao, guabo, plantain, etc.) |
| WD source | Global Wood Density Database (Chave 2009) |
| Height | Estimated from UAV-derived DSM |

**Why this is the ideal first external dataset:**

1. **Field-measured DBH available.** Unlike GKVK which uses Jucker from crown area,
   ReforesTree AGB uses FIELD-MEASURED DBH. This means we can test TWO allometric
   scenarios on the same dataset:
   - Scenario A: Apply Jucker from crown area (maximum tautology — expected LSI=1.000)
   - Scenario B: Use Chave with field DBH (reduced tautology — expected LSI=0.6–0.8)
   - Comparing A vs. B directly demonstrates HOW MUCH leakage varies by label type

2. **Different continent, ecosystem, species.** Ecuador tropical agroforestry vs.
   India urban campus. If Gabor shows LSI≈1.0 in both, the claim is cross-continental.

3. **High species diversity.** 10 species with different WD → larger allometric residuals
   → higher power to detect genuine spectral signal.

4. **Existing publications.** The dataset has been used in published papers — independent
   verification of data quality.

**Preprocessing required:**
1. Download GeoJSON crown polygons + field data from Zenodo
2. Download UAV imagery (large file: ~20 GB per plot)
3. Extract Gabor, VI, RGB features per crown polygon (same pipeline as GKVK)
4. Compute Jucker AGB from crown area (test scenario)
5. Match with field AGB from Chave equation (provided in dataset)
6. Create NPZ in GKVK-compatible format

**Compatibility with current codebase:** MINOR ADAPTER (feature extraction pipeline
works on any GeoJSON + GeoTIFF; only the data loading paths need updating)

**Estimated implementation effort:** 3–5 weeks (data download, preprocessing, validation)

**Statistical power:** n_test = 4664/5 = 933 per fold → min detectable r = 0.065 (better than GKVK per fold due to larger genuine variance expected)

**Expected framework findings:**
- Jucker scenario: LSI ≈ 0.98–1.00 (same tautology mechanism, different site)
- Chave+DBH scenario: LSI ≈ 0.50–0.70 (reduced tautology, genuine signal possible)
- Gabor 3px,8px,21px: RBIS ≈ 0 in both scenarios (mechanism is site-independent)
- NDVI/ExG features: RBIS > 0 in Chave scenario (species identity matters more with higher WD variation)

---

### Dataset 2: NEON AOP + Vegetation Structure

**Citation:** National Ecological Observatory Network (2023). Multiple products.
- Airborne Observation Platform (AOP): DP1.30003.001 (RGB), DP1.30001.001 (LiDAR)
- Woody plant vegetation structure: DP1.10098.001 (field DBH, species, coordinates)

**Access:** NEON Data Portal: data.neonscience.org
License: CC0 (public domain — no restrictions)
Access method: neonUtilities R package or API download

**Dataset properties:**
| Property | Value |
|---|---|
| Location | 81 sites across USA (multiple biomes) |
| Area | Varies by site; typically 100–1000 ha AOP coverage |
| n crowns per site | 200–3,000 (after segmentation) |
| Imagery | 1m RGB + 1m LiDAR (discrete + waveform) |
| Crown polygons | Available from NeonTreeEvaluation benchmark |
| AGB labels | Field DBH + Jenkins (2003) / Chave (2014) allometry |
| Species | 50–200 species per site |
| WD source | USDA Forest Service + Global WD Database |

**Key NEON sites for this framework:**

| Site | Biome | Key species | n crowns (est) | Priority |
|---|---|---|---|---|
| OSBS (Ordway-Swisher, FL) | Longleaf pine | Pinus palustris | ~2000 | HIGH |
| BART (Bartlett, NH) | N. hardwood | Fagus, Acer | ~1500 | HIGH |
| SJER (San Joaquin, CA) | Blue oak woodland | Quercus douglasii | ~1000 | HIGH |
| SERC (Smithsonian, MD) | Temperate deciduous | Mixed | ~1200 | HIGH |
| TEAK (Teakettle, CA) | Sierra Nevada mixed | Abies, Pinus | ~800 | MEDIUM |

**Why NEON adds what ReforesTree doesn't:**

1. **Multi-biome coverage.** 5 NEON sites = 5 independent ecosystem validations.
2. **LiDAR available.** Can add height as dominant variable and test the extended
   framework (residualize on area + height) alongside the RGB-only version.
3. **Most cited publicly available forest dataset.** Publishing results on NEON gives
   maximum visibility and reproducibility.
4. **Crown detection benchmark.** NeonTreeEvaluation provides validated crown polygons
   for several NEON sites — no need to generate from scratch.

**Preprocessing required:**
1. Download AOP RGB from NEON portal (500 GB+ total for 5 sites)
2. Download crown polygons from NeonTreeEvaluation (github.com/weecology/NeonTreeEvaluation)
3. Match crown polygons with field vegetation structure dataset (spatial join)
4. Extract features per polygon (Gabor, VI, RGB means)
5. Compute AGB from field DBH using appropriate allometry
6. Create NPZ per site

**Compatibility:** MINOR to MODERATE ADAPTER (NEON files are GeoTIFF + CSV; need spatial joining to link field DBH to crown polygons)

**Estimated implementation effort:** 6–10 weeks (data volume is the main challenge)

**Statistical power:** Pooled 5 sites (n≈7,500): min detectable r = 0.051 — similar to GKVK

**Expected framework findings:**
- r(AGB, crown_area) at NEON: lower than GKVK because DBH is field-measured
- Expected r_allom ≈ 0.75–0.85 per site (DBH correlates with area but not perfectly)
- This is the INTERESTING case: intermediate tautology
- Gabor RPPT: expected LSI = 0.85–0.98 (lower than GKVK because residuals are larger)
- NIR features from AOP hyperspectral (if used): RBIS might be 0.03–0.10 (genuine LAI signal)

---

### Dataset 3: NeonTreeEvaluation Benchmark (Weinstein et al. 2021)

**Citation:** Weinstein et al. (2021). "A remote sensing derived data set of 100 million
individual tree crowns for the National Ecological Observatory Network." PLOS Computational
Biology.

**Access:** github.com/weecology/NeonTreeEvaluation
Zenodo: doi.org/10.5281/zenodo.5765772
License: CC BY 4.0

**Dataset properties:**
| Property | Value |
|---|---|
| Location | 22 NEON sites across USA |
| n crowns | 100+ million (algorithmically detected); ~22,000 manual annotations |
| Imagery | 1m RGB (AOP) |
| Crown polygons | Manual annotations available for evaluation plots |
| AGB labels | Must be joined from NEON vegetation structure DP1.10098.001 |
| Species | From NEON field surveys |

**Key advantage:** Crown polygons already exist (validated by the benchmark paper). Reduces
preprocessing from "segment everything" to "join polygons with field data."

**Key limitation:** AGB matching requires spatial join between crown polygons (locations)
and stem coordinates (field measured) — requires careful GIS work within a tolerance radius.

**Compatibility:** MINOR ADAPTER

**Estimated implementation effort:** 4–6 weeks (GIS join is the bottleneck)

---

### Dataset 4: IDTReeS 2019 Competition Data

**Citation:** Marconi et al. (2019). "A data scientist's guide to streamlined ITC mapping."
IEEE GRSS Data Fusion Contest 2019.

**Access:** IEEE DataPort: ieee-dataport.org/competitions/2019-ieee-grss-data-fusion-contest
License: Competition license (free for non-commercial research)

**Dataset properties:**
| Property | Value |
|---|---|
| Location | 4 NEON sites (SJER, OSBS, TEAK, SERC) |
| n crowns (training) | ~4,000 annotated crowns |
| Imagery | 1m RGB + hyperspectral (369 bands) + LiDAR |
| Crown polygons | Competition-provided shapefiles |
| AGB labels | Must be joined from NEON vegetation structure |
| Species | Competition labels available (36 species) |

**Key advantage:** Hyperspectral (369 bands) available — allows testing genuine NIR/SWIR
spectral AGB prediction in the framework, which is the most important extension beyond RGB.

**Key limitation:** Hyperspectral requires dimension reduction before feature extraction;
cannot use same Gabor pipeline directly.

**Compatibility:** MODERATE ADAPTER (hyperspectral pipeline different from RGB)

**Estimated implementation effort:** 6–8 weeks (hyperspectral processing is non-trivial)

---

### Dataset 5: Pan-European Airborne Forest Dataset (Dalponte et al.)

**Citation:** Dalponte et al. (2016). "Tree-centric mapping of forest carbon density
from multispectral aerial data." European Journal of Remote Sensing.

**Access:** Data partially available on request / supplement to the paper.
Some accompanying datasets on Forest-2-Market or EU OpenData portals.
License: Varies (some CC, some request-based)

**Dataset properties:**
| Property | Value |
|---|---|
| Location | Trento, Italy (Alpine mixed forest) |
| n crowns | ~1,200 ITC with biomass estimates |
| Imagery | Multispectral aerial (RGB + NIR) at ~1m |
| Crown polygons | Available in paper supplements |
| AGB labels | Field-based + allometric (Jucker or similar) |
| Species | ~15 species |

**Key advantage:** European temperate forest. Third continent, third ecosystem.

**Key limitation:** Smaller n (~1,200 crowns), accessibility varies by specific dataset version.

**Compatibility:** MINOR ADAPTER

**Estimated implementation effort:** 3–4 weeks (if data is accessible without significant barriers)

---

## Tier 2: Secondary Datasets (useful but more complex to access)

### Orchard dataset: ACFR Orchard Dataset

**Citation:** Sa et al. (2016). "DeepFruits: A Fruit Detection System Using Deep Neural
Networks." Sensors.

**Access:** github.com/PRBonn/PartiallyObservedData (partial availability)
Various orchard datasets from Australian Centre for Field Robotics.

**Why useful:** Orchards are the ideal "clean" test case (single species, regular structure,
accurate crown delineation). Demonstrating LSI=1.0 in a commercial orchard would be the
clearest possible demonstration of the allometric tautology with no confounds.

**Challenge:** Most orchard datasets lack per-tree biomass labels. UAV imagery is often
available but AGB is not measured. Would require applying Jucker to extracted crown areas.

**Compatibility:** MINOR ADAPTER (but requires computing Jucker AGB from scratch)

### Tropical Forest: BIOMASS 3D Tropical Forest Dataset

**Citation:** Various BIOMASS-related Copernicus datasets.
African Tropical Forest Biomass from ALOS/Sentinel-1 (plot level, not ITC)

**Why not ideal:** Most tropical forest biomass datasets are at plot level (>0.25 ha),
not ITC level. Sub-metre ITC tropical forest datasets with AGB are rare and mostly
not publicly available.

**Exception:** Some Amazon UAV datasets from specific research groups are becoming
available (e.g., Marra et al. 2022 in TREES journal) but access is request-based.

---

## Framework Portability Analysis

### What the current codebase requires (input format)

```python
# Current NPZ format (GKVK)
data = np.load('multimodal_features_v3.npz', allow_pickle=True)
X          = data['X']            # (n, p) float feature matrix
y_agb      = data['y_agb']        # (n,) AGB in kg
y_species  = data['y_species']    # (n,) int species label
feature_names = data['feature_names']  # (p,) str array
# Crown area is at index fnames.index('geom_area_m2')
# Crown diam is at index fnames.index('geom_diameter_m')
```

### Generic Adapter Interface (designed)

```python
class DatasetAdapter:
    """
    Abstract base class for dataset adapters.
    Any new dataset needs only to implement these 4 methods.
    """
    def load_features(self) -> np.ndarray:
        """Returns (n, p) feature matrix"""
        raise NotImplementedError

    def load_agb(self) -> np.ndarray:
        """Returns (n,) AGB in kg (any allometric type)"""
        raise NotImplementedError

    def load_crown_geometry(self) -> tuple:
        """Returns (crown_area_m2, crown_diameter_m) — both (n,) arrays"""
        raise NotImplementedError

    def load_species(self) -> np.ndarray:
        """Returns (n,) int species labels (0=unknown is acceptable)"""
        return np.zeros(len(self.load_agb()), dtype=int)

    def feature_names(self) -> list:
        """Returns list of feature name strings"""
        raise NotImplementedError

    def to_npz(self, path: str):
        """Saves to GKVK-compatible NPZ format"""
        np.savez(path,
                 X=self.load_features(),
                 y_agb=self.load_agb(),
                 y_species=self.load_species(),
                 feature_names=self.feature_names())
```

### Portability by Dataset

| Dataset | Feature extraction needed? | AGB labels | Adapter type | Weeks |
|---|---|---|---|---|
| ReforesTree | YES (from UAV RGB) | Field DBH available | MINOR | 3–5 |
| NEON (NeonTreeEval) | YES (from AOP RGB) | Join needed | MODERATE | 6–10 |
| IDTReeS | YES (RGB + HSI) | Join needed | MODERATE | 6–8 |
| Dalponte (Alpine) | NO (features in paper) | Field-based | MINOR | 3–4 |
| ACFR Orchards | YES | Must compute Jucker | MINOR | 2–3 |

**Current scripts that are PLUG-AND-PLAY once NPZ exists:**
- `phase_analysis_fast.py` — all metrics, RPPT, PDS, RBIS, LSI, GRI
- All Phase 1–4 analysis scripts

**Current scripts that need adaptation:**
- Feature extraction (Gabor + VI + colour): works on any GeoTIFF + GeoJSON but paths are hardcoded
- Crown polygon loading: GKVK-specific JSON format → needs GeoJSON/Shapefile reader

---

## Summary: Recommended Dataset Priority

| Priority | Dataset | Key advantage | Effort | Weeks |
|---|---|---|---|---|
| 1 | ReforesTree (Ecuador) | Field DBH + tropical agroforestry + CC license | MINOR | 3–5 |
| 2 | NeonTreeEvaluation (USA) | Multiple biomes + validated polygons + CC0 | MODERATE | 6–10 |
| 3 | IDTReeS 2019 (USA) | Hyperspectral + LiDAR + species labels | MODERATE | 6–8 |
| 4 | ACFR Orchards (Australia) | Single-species clean test case | MINOR | 2–3 |
| 5 | Dalponte Alpine (Italy) | European temperate forest | MINOR | 3–4 |

**Start with ReforesTree.** It offers the best return on effort: 3–5 weeks of work,
two independent continents, field-measured DBH for the dual-allometry comparison,
and a NeurIPS publication establishing data quality.
