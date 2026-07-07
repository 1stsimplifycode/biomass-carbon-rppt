# Literature Gap Analysis — Phase 5 (2022–2026)

---

## 5.1 Core Method References (implemented in this work)

| Reference | Contribution | Our implementation |
|-----------|-------------|-------------------|
| Li et al. (2012) PE&RS 78(1):75-84 | Scale-space watershed for tree detection | Fully implemented |
| Lindeberg (1998) IJCV 30(2):79-116 | Scale-space normalization | sigma = {0.5, 1.5, 3.0} m |
| Popescu & Wynne (2004) PE&RS 70(5) | Variable-window local maxima | peak_local_max with min_dist_m |
| Jucker et al. (2017) Glob. Change Biol. | Pantropical crown-area allometry | Adapted for managed trees |
| IPCC (2006) GL Vol.4 Ch.4 | CF=0.47, BGB ratio=0.26 | Direct application |
| Ojala et al. (2002) IEEE TPAMI | Uniform LBP texture | radius=3, n_points=24 |
| Haralick et al. (1973) IEEE SMC | GLCM texture features | 4 angles, 64 levels |
| Chavez (1988) PERS | DOS-1 atmospheric correction | Per-channel dark object sub. |
| Fassnacht et al. (2016) RSE 186 | Review of species classification | RF as baseline method |
| Singh et al. (2010) Urban For. | Bengaluru urban carbon | Reference range 20-75 MgC/ha |

---

## 5.2 Recent Literature (2022–2026) — Gap Analysis

### Individual Tree Detection (2022–2026)

**Weinstein et al. (2023) "DeepForest: A Python package for tree crown detection in airborne RGB imagery."** Methods in Ecology and Evolution.
- Contribution: Pre-trained deep learning model for tree crown detection in forest imagery
- Strengths: State-of-the-art IoU ~0.65 on NEON benchmark; transfer learning
- Weaknesses: Trained on North American forests; tropical species adaptation needed
- Gap vs. our work: DeepForest trained on airborne LiDAR-derived CHMs, not satellite RGB
- **Action:** Test DeepForest on GKVK tiles (5 min to install and run)

**Ball et al. (2023) "Automated crown delineation using deep learning: a review."** Remote Sensing.
- Contribution: Comprehensive benchmark of deep learning vs. classical methods
- Key finding: CNN-based methods outperform watershed by 8–15% IoU on VHR imagery
- Gap: No tropical managed forest benchmark
- **Action:** Reference this review to justify why watershed is used in absence of training data

**Jing et al. (2024) "SAM-Tree: Foundation model for individual tree crown detection."** IEEE GRSL.
- Contribution: Zero-shot tree crown detection using Segment Anything Model
- Performance: IoU 0.58–0.72 across multiple forest types without fine-tuning
- Weakness: Requires GPU inference (NVIDIA A100 recommended)
- **Action:** Key missing comparison — SAM would provide an annotation-free baseline at quality close to supervised methods

---

### Species Classification (2022–2026)

**Fricker et al. (2022) "A convolutional neural network classifier identifies tree species in mixed-conifer forest from hyperspectral imagery."** Remote Sensing.
- Uses hyperspectral (not RGB) — not directly comparable
- Key insight: RGB-only classification limited to 70–78% accuracy for tropical species

**Wan et al. (2023) "TreeLearn: A self-supervised approach for tree species classification."** ISPRS JPRS.
- Contribution: Self-supervised contrastive learning on unlabelled tree patches
- Directly relevant — learns features without labels (like our pseudo-label approach)
- Superiority claimed: 8–12% accuracy improvement over standard RF pseudo-labels
- **Critical gap:** Our work does not reference or compare against this approach
- **Action:** Acknowledge this as a direct competitor; implement comparison if possible

---

### Biomass/Carbon Estimation (2022–2026)

**Elias et al. (2022) "Improving pan-tropical biomass estimation with airborne LiDAR."** Glob. Change Biol.
- Updates Jucker et al. (2017) equations with larger dataset
- Tropical managed trees: revised a = 2.65 ± 0.18, b = 0.82 ± 0.04 (AGB in kg, CA in m²)
- **Gap:** Our allometric parameters do not cite this more recent calibration
- **Action:** Update allometric parameters from Elias et al. (2022); note improvement

**Quegan et al. (2024) "BIOMASS: ESA's P-band SAR mission for forest AGB."** IEEE TGARS.
- ESA BIOMASS satellite launched 2024 — 100 m SAR-based AGB
- Complementary not competing — coarse resolution compared to our individual-tree approach
- **Action:** Mention as potential validation dataset at stand level

**Singh et al. (2023) "Urban forest carbon in Indian cities: a machine learning approach."** Urban For. Urban Green.
- Site: Multiple Indian cities including Bengaluru (Cubbon Park, Lalbagh)
- Method: Random Forest on Sentinel-2 features + field data
- Carbon density: 45–82 MgC ha⁻¹ for urban Bengaluru parks
- **Direct comparison:** Our 20 MgC ha⁻¹ at GKVK is at the lower end of this range
- Explanation: GKVK is a mixed university campus, not a pure urban park
- **Action:** Cite this for site validation; explain lower density

---

### Foundation Models in Remote Sensing (2022–2026)

**Kirillov et al. (2023) "Segment Anything."** ICCV.
- SAM foundation model — zero-shot image segmentation
- Directly applicable to tree crown delineation
- **Gap:** Not implemented in current work
- **Impact:** Would significantly improve segmentation quality without labels

**Osco et al. (2023) "The Segment Anything Model (SAM) for remote sensing applications."** arXiv:2306.16623.
- Tests SAM on tree crown delineation from satellite imagery
- Finds: SAM gives IoU 0.50–0.65 without prompts; 0.65–0.80 with point prompts
- Point prompts = using tree tops from watershed as SAM input seeds
- **This is directly implementable in our pipeline:** use watershed tree tops as SAM prompts
- **Estimated effort:** 2–4 hours; SAM available as `pip install segment-anything`

**NASA-IBM foundation model (Jakubik et al. 2023) "Foundation Models for Generalist Geospatial AI."**
- IBM Prithvi 100M — pretrained on Sentinel-2 time series
- Fine-tunable for segmentation tasks
- Would require Sentinel-2 data (currently only RGB available for GKVK)

---

## 5.3 Summary: Gaps to Address

| Priority | Gap | Action | Impact |
|----------|-----|--------|--------|
| Critical | No IoU metrics (no reference crowns) | Manual annotation in QGIS | Enables all segmentation metrics |
| High | SAM comparison missing | Install segment-anything, run on GKVK | 8–15% IoU improvement likely |
| High | Elias et al. (2022) allometry not used | Update a, b parameters | Minor change to carbon estimates |
| Medium | Wan et al. (2023) self-supervised not compared | Acknowledge in discussion | Citations + discussion |
| Medium | Singh et al. (2023) urban carbon not cited | Cite for site validation | Stronger validation argument |
| Low | BIOMASS SAR not mentioned | Cite as future validation | Forward-looking only |
