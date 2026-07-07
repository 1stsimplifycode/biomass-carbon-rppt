# Reproducibility Report — Category 10

**Score: 7.5 / 10**  
*(Well above average for this type of study; deductions for external data dependency and partial environment lock.)*

---

## 10.1 Deterministic Execution

### Fixed random seeds:
| Component | Seed | Location |
|-----------|------|----------|
| Monte Carlo uncertainty | 42 | `MonteCarloCarbonUncertainty.__init__` |
| Crown NMS deduplication | 42 | `_nms_dedup_crowns` (uses sorted order, deterministic) |
| RF species classifier | 42 | `CrownSpeciesClassifier.__init__` |
| RF biomass regressor | 42 | `RandomForestBiomassModel.__init__` |
| XGBoost | 42 | `XGBoostBiomassModel.__init__` |
| LightGBM | 42 | `LightGBMBiomassModel.__init__` |
| Data splits | 42 | `train_test_split`, `KFold` |

**Status:** All stochastic components use fixed seed 42. ✓

### Deterministic pipeline stages:
- DOS-1, CLAHE: deterministic (no randomness) ✓
- Vegetation index computation: deterministic ✓
- Gaussian scale-space smoothing: deterministic ✓
- Watershed segmentation: deterministic ✓
- Allometric biomass: deterministic ✓

---

## 10.2 Environment Lock Files

### requirements.txt (existing):
Key packages with versions pinned:
```
numpy>=1.24
scipy>=1.10
scikit-learn>=1.3
scikit-image>=0.21
rasterio>=1.3
opencv-python>=4.8
lightgbm>=4.0
xgboost>=2.0
matplotlib>=3.7
pyyaml>=6.0
```

**Gap:** Versions are pinned as minimums, not exact. For full reproducibility:
```bash
pip freeze > requirements.lock
```
This ensures exact package versions are captured.

### environment.yml (existing):
Conda environment specification with Python 3.11. Adequate for reproduction.

---

## 10.3 Reproducible Configs

All pipeline parameters are in `configs/gkvk_config.yaml`:
- GSD: 0.3 m
- Imagery zoom level: 19
- Crown detection parameters (min_dist_m, NMS)
- Allometric parameters (a, b, CF, BGB per species)
- Carbon accounting (IPCC CF, BGB ratio, MC samples)
- Output paths

**Status:** Config-driven pipeline — no hardcoded parameters in scripts. ✓

---

## 10.4 Experiment Tracking

**Current status:** JSON reports saved per run to `outputs/gkvk/reports/`:
- `gkvk_isprs_report.json` — full results with all parameters
- `gkvk_crowns_isprs.json` — per-crown data

**Missing:** 
- MLflow or similar experiment tracking
- Automatic logging of config hash with each run
- Git commit hash in output reports

**Recommendation:**
```python
import subprocess
git_hash = subprocess.check_output(['git', 'rev-parse', 'HEAD']).decode().strip()
report['git_hash'] = git_hash
report['config_hash'] = hashlib.md5(yaml_str.encode()).hexdigest()
```

---

## 10.5 Documentation Completeness

| Document | Status |
|----------|--------|
| README.md | Exists, covers installation and usage |
| PROJECT_PLAN.md | Exists, 8-phase roadmap |
| RESEARCH_LOG.md | Exists |
| configs/gkvk_config.yaml | Complete, annotated |
| Docstrings in source files | Comprehensive with references |
| Inline code comments | Minimal (by design — well-named variables) |

---

## 10.6 One-Click Reproduction

### Windows batch file (gkvk_pipeline.bat):
```bat
python scripts/acquire_gkvk_data.py
python scripts/prepare_gkvk_data.py
python scripts/run_gkvk_isprs.py
```

**Status:** Exists and functional. ✓

### External dependency warning:
- ESRI World Imagery tiles require internet access during download
- Tiles are cached locally after first download
- Total download: ~324 PNG tiles (~18 MB)

---

## 10.7 Missing for Perfect Reproducibility

1. Exact tile download timestamps (imagery may change over time)
2. MLflow experiment tracking
3. Docker container (for complete OS-level reproducibility)
4. Pinned exact package versions (requirements.lock)
5. Git commit hash in output reports

---

## 10.8 Score Justification

| Criterion | Score | Evidence |
|-----------|-------|---------|
| Fixed random seeds | 9/10 | All stochastic ops seeded |
| Config-driven pipeline | 9/10 | No hardcoded params |
| Environment specification | 7/10 | requirements.txt + conda |
| Experiment tracking | 5/10 | JSON reports but no MLflow |
| Documentation | 8/10 | Comprehensive docstrings + README |
| One-click reproduction | 8/10 | Batch files exist |
| External data reproducibility | 6/10 | Imagery may change over time |
| **Overall** | **7.5/10** | |
