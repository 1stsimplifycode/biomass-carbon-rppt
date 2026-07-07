# Open Source Strategy
## leakage-check: A Python toolkit for detecting allometric leakage in ITC AGB models

**Date:** 2026-06-27
**Principle:** The toolkit must be usable by someone who has never read the paper.
If it requires reading the paper to use it, it will not be adopted.

---

## Repository Structure

```
leakage-check/
│
├── leakage_check/                  # Main package
│   ├── __init__.py                 # Public API exports
│   ├── metrics.py                  # PDS, RBIS, LSI, GRI
│   ├── rppt.py                     # Residual Predictive Power Test
│   ├── allometric.py               # LFDT, allometric model fitting
│   ├── spatial.py                  # Moran's I, spatial block CV
│   ├── report.py                   # Auto-generate diagnostic tables
│   ├── viz.py                      # Plotting utilities (optional dependency)
│   └── adapters/
│       ├── __init__.py
│       ├── base.py                 # Abstract DatasetAdapter
│       ├── npz.py                  # NPZ format (GKVK-compatible)
│       ├── geojson.py              # GeoJSON polygons + GeoTIFF imagery
│       ├── neon.py                 # NEON-specific loader
│       └── reforesTree.py          # ReforesTree loader
│
├── tests/
│   ├── __init__.py
│   ├── test_metrics.py             # Unit tests for all 4 metrics
│   ├── test_rppt.py                # RPPT protocol tests
│   ├── test_allometric.py          # LFDT tests
│   ├── test_spatial.py             # Moran's I tests
│   ├── test_adapters.py            # Adapter loading tests
│   └── fixtures/
│       └── synthetic_data.npz      # Small synthetic dataset for tests
│
├── notebooks/
│   ├── 01_quickstart.ipynb         # 5-minute demo on synthetic data
│   ├── 02_gkvk_demo.ipynb          # Full GKVK analysis (replicates paper)
│   ├── 03_reforesTree_demo.ipynb   # ReforesTree analysis
│   └── 04_custom_dataset.ipynb     # How to use your own dataset
│
├── docs/
│   ├── index.md                    # Landing page
│   ├── quickstart.md               # 10-minute getting started
│   ├── api_reference.md            # Auto-generated from docstrings
│   ├── theory.md                   # Framework theory (links to paper)
│   ├── datasets.md                 # Supported and tested datasets
│   └── contributing.md             # Community contribution guide
│
├── benchmarks/
│   ├── gkvk_expected.json          # Expected values for GKVK (regression test)
│   ├── synthetic_expected.json     # Expected values for synthetic data
│   └── run_benchmarks.py           # Script to verify results match
│
├── .github/
│   ├── workflows/
│   │   ├── ci.yml                  # Run tests on push/PR
│   │   └── publish.yml             # Publish to PyPI on tag
│   └── ISSUE_TEMPLATE.md
│
├── pyproject.toml                  # Build configuration
├── setup.py                        # Legacy compatibility
├── requirements.txt                # Minimal dependencies
├── requirements-dev.txt            # Development dependencies
├── LICENSE                         # MIT (maximizes adoption)
└── README.md                       # Clear, minimal, code-first
```

---

## Python API

### Core functions

```python
from leakage_check import (
    allometric_diagnostic,  # Complete diagnostic in one call
    pds,                    # Proxy Dependence Score
    rbis,                   # Residual Biological Information Score
    lsi,                    # Leakage Sensitivity Index (model-level)
    gri,                    # Geometry Reliance Index
    rppt,                   # Residual Predictive Power Test
    lfdt,                   # Label-Feature Dependency Test
)
```

### Primary function: allometric_diagnostic

```python
def allometric_diagnostic(
    X: np.ndarray,                # (n, p) feature matrix
    y_agb: np.ndarray,            # (n,) AGB in kg (any allometric type)
    area: np.ndarray,             # (n,) crown area in m2
    diam: np.ndarray = None,      # (n,) crown diameter in m (optional)
    feature_names: list = None,   # Feature name strings
    model: str = 'rf',            # 'rf', 'ridge', 'lgbm'
    n_cv: int = 5,                # Cross-validation folds
    n_estimators: int = 200,      # For RF/LGBM
    seed: int = 42,
    spatial_coords: np.ndarray = None,  # (n, 2) for Moran's I
    verbose: bool = True
) -> DiagnosticReport:
    """
    Run the complete allometric leakage diagnostic.

    Returns a DiagnosticReport with:
    - lfdt: Label-Feature Dependency Test results
    - rppt: Residual Predictive Power Test results
    - pds: Proxy Dependence Score per feature
    - rbis: Residual Biological Information Score per feature
    - lsi: Leakage Sensitivity Index per model
    - gri: Geometry Reliance Index
    - morans_i: Spatial autocorrelation (if coords provided)
    """
```

### DiagnosticReport class

```python
class DiagnosticReport:
    # Properties
    lfdt: dict                # r(label, area), r2_allom, residual_std
    feature_scores: pd.DataFrame  # pds, rbis per feature
    model_scores: dict        # lsi, gri per model variant
    morans_i: float           # None if no coords provided

    # Methods
    def to_markdown(self) -> str:
        """Returns formatted markdown table — pasteable into paper"""

    def to_latex(self) -> str:
        """Returns LaTeX table"""

    def to_dict(self) -> dict:
        """Returns JSON-serializable dict"""

    def save(self, path: str):
        """Saves JSON report"""

    def plot(self):
        """Generates 4-panel diagnostic figure (requires matplotlib)"""
        # Panel 1: r(feature, area) vs r(feature, AGB) scatter (proxy detection)
        # Panel 2: R2_raw vs R2_resid bar chart (LSI visualisation)
        # Panel 3: PDS distribution (feature-level proxy content)
        # Panel 4: RBIS bar chart (genuine signal)

    def warn_if_leakage(self, threshold: float = 0.80):
        """Prints warning if any model has LSI > threshold"""
```

### Minimal usage example (30 lines)

```python
import numpy as np
from leakage_check import allometric_diagnostic

# Load your data — just 4 arrays
X        = np.load('features.npy')          # (n, p)
y_agb    = np.load('agb_kg.npy')            # (n,) AGB in kg
area_m2  = np.load('crown_area.npy')        # (n,) crown area
diam_m   = np.load('crown_diam.npy')        # (n,) crown diameter
names    = open('feature_names.txt').read().split('\n')

# Run complete diagnostic — one function call
report = allometric_diagnostic(
    X=X, y_agb=y_agb, area=area_m2, diam=diam_m,
    feature_names=names,
    model='rf', n_cv=5, seed=42
)

# View results
print(report.to_markdown())
report.plot()
report.save('leakage_diagnostic.json')

# Check for leakage
report.warn_if_leakage(threshold=0.80)
# >> WARNING: Model 'rf_all_features' has LSI=0.998 > 0.80
# >> This indicates substantial allometric leakage.
# >> Spectral skill may be overstated. See diagnostic report for details.
```

---

## CLI Interface

```bash
# Install
pip install leakage-check

# Run on NPZ file (GKVK format)
leakage-check run \
    --data multimodal_features_v3.npz \
    --area-col geom_area_m2 \
    --diam-col geom_diameter_m \
    --agb-col y_agb \
    --model rf \
    --output leakage_report.json

# Run on CSV file
leakage-check run \
    --data crowns.csv \
    --features-cols gabor_0_21 gabor_90_21 ndvi exg \
    --area-col crown_area \
    --agb-col agb_field \
    --output leakage_report.json

# Generate paper-ready table from existing report
leakage-check table leakage_report.json --format latex > table1.tex

# Run benchmark (verify installation)
leakage-check benchmark
# >> GKVK baseline: Gabor LSI=1.000 [PASS], RBIS=0.000 [PASS]
# >> All expected values match. Installation verified.
```

---

## Unit Tests

```python
# tests/test_metrics.py

def test_pds_pure_proxy():
    """Feature perfectly correlated with area should have PDS=1.0"""
    n = 1000
    area = np.random.lognormal(4.5, 0.7, n)
    # Create feature = area + noise
    feat = area + np.random.normal(0, 0.01, n)
    agb  = area ** 1.5 * np.random.lognormal(0, 0.01, n)
    result = pds(feat, area, agb)
    assert 0.95 < result < 1.05, f"Pure proxy PDS should be ~1.0, got {result}"

def test_pds_pure_biological():
    """Feature orthogonal to area should have PDS~0"""
    n = 1000
    area = np.random.lognormal(4.5, 0.7, n)
    feat = np.random.normal(0, 1, n)  # completely independent of area
    agb  = area ** 1.5 + feat * 50   # feat contributes genuinely to AGB
    result = pds(feat, area, agb)
    assert result < 0.1, f"Biological PDS should be near 0, got {result}"

def test_rbis_zero_for_proxy():
    """Feature that is size proxy should have RBIS=0 on residuals"""
    n = 1000
    area = np.random.lognormal(4.5, 0.7, n)
    feat = 1/area + np.random.normal(0, 0.001, n)  # size proxy
    agb  = area ** 1.5
    # Perfect allometric model: residuals = 0
    resid = np.random.normal(0, 0.01, n)  # pure noise residuals
    result = rbis(feat, resid)
    assert result < 0.05, f"Proxy feature RBIS should be near 0, got {result}"

def test_lsi_pure_proxy():
    """Model recovering allometric equation should have LSI=1.0"""
    r2_raw = 0.85
    r2_resid = -0.003
    result = lsi(r2_raw, r2_resid)
    assert abs(result - 1.0) < 0.01, f"Pure proxy LSI should be 1.0, got {result}"

def test_lsi_genuine_signal():
    """Model predicting better on residuals than raw should have LSI<0"""
    r2_raw = 0.35
    r2_resid = 0.50
    result = lsi(r2_raw, r2_resid)
    assert result < 0, f"Genuine signal LSI should be negative, got {result}"

def test_gri_geometry_dependent():
    """Model requiring geometry should have GRI close to 1"""
    r2_full = 0.998
    r2_spectral = 0.010
    result = gri(r2_full, r2_spectral)
    assert result > 0.98, f"Geometry-dependent GRI should be near 1, got {result}"

def test_rppt_returns_both_r2():
    """RPPT should return R2_raw and R2_resid in a dict"""
    X = np.random.randn(500, 10)
    y = np.random.lognormal(2, 0.5, 500)
    area = np.random.lognormal(4.5, 0.7, 500)
    result = rppt(X, y, area)
    assert 'r2_raw' in result
    assert 'r2_residual' in result
    assert 'lsi' in result

def test_diagnostic_report_serializable():
    """DiagnosticReport should be JSON serializable"""
    import json
    X = np.random.randn(500, 10)
    y = np.random.lognormal(2, 0.5, 500)
    area = np.random.lognormal(4.5, 0.7, 500)
    report = allometric_diagnostic(X=X, y_agb=y, area=area, n_estimators=10, n_cv=3)
    json_str = json.dumps(report.to_dict())
    assert len(json_str) > 100
```

---

## Continuous Integration

```yaml
# .github/workflows/ci.yml
name: CI

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ['3.9', '3.10', '3.11', '3.12']

    steps:
      - uses: actions/checkout@v3
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: ${{ matrix.python-version }}
      - name: Install dependencies
        run: pip install -e ".[dev]"
      - name: Run tests
        run: pytest tests/ -v --tb=short
      - name: Run benchmarks
        run: python benchmarks/run_benchmarks.py
      - name: Check code style
        run: ruff check leakage_check/
```

---

## Benchmark Suite

```python
# benchmarks/run_benchmarks.py

EXPECTED_VALUES = {
    'gkvk': {
        'r2_allom': (0.9970, 0.9985),         # tight bounds
        'residual_std': (0.0180, 0.0195),
        'gabor_all_lsi': (0.995, 1.005),       # must be near 1.0
        'gabor_all_rbis': (0.000, 0.005),      # must be near 0
        'vi_lsi': (-0.40, -0.20),              # must be negative
        'json_exg_rbis': (0.20, 0.30),         # must be ~0.243
    }
}

def run_gkvk_benchmark(data_path: str) -> dict:
    """Verify that the paper's results are reproducible."""
    data = np.load(data_path, allow_pickle=True)
    # ... run full diagnostic
    # ... compare to EXPECTED_VALUES
    # ... pass/fail per metric
```

The benchmark suite serves two purposes:
1. Verifies that the package installation is correct
2. Demonstrates reproducibility of the paper's main results

Any researcher who runs `leakage-check benchmark --data gkvk.npz` gets a pass/fail
table showing that every published metric is reproduced within tolerance.

---

## Documentation Plan

### README (minimal, code-first)

```markdown
# leakage-check

Detect allometric leakage in individual tree crown biomass models.

## Install
pip install leakage-check

## Quick start
from leakage_check import allometric_diagnostic
report = allometric_diagnostic(X=features, y_agb=agb, area=crown_area, diam=crown_diam)
print(report.to_markdown())

## What it detects
If your AGB labels are derived from crown area (Jucker 2017 or similar),
your model may be learning crown geometry rather than spectral AGB signal.
This package quantifies the leakage with four metrics: PDS, RBIS, LSI, GRI.

## Paper
[link when published]

## Citation
[BibTeX when published]
```

The README should not contain theory. Theory is in the paper. README is code.

---

## Community Contribution Guide

### What the project accepts

1. **New dataset adapters** — the highest-value contribution
   - Must include: loader, test, expected benchmark values
   - Adds the dataset to the official benchmark suite

2. **New model adapters** — extending beyond RF/Ridge
   - CNN/ViT RPPT implementations
   - Must include: interface documentation, example notebook

3. **Bug fixes and performance improvements**

4. **Documentation improvements** — especially new-user tutorials

### What the project does NOT accept

1. Alternative metric definitions (creates fork confusion)
2. Changes to core metric formulas (PDS/RBIS/LSI/GRI are published definitions)
3. Datasets without open licenses

---

## Minimum Viable Package (for paper submission)

For paper submission, the package must contain:
- [x] allometric_diagnostic() function
- [x] PDS, RBIS, LSI, GRI as standalone functions
- [x] NPZ adapter (GKVK-compatible)
- [x] 5 unit tests (one per metric)
- [x] GKVK benchmark (reproduce paper results)
- [x] README with installation + quick start
- [x] MIT license

**Estimated implementation time for MVP:** 2–3 weeks

**PyPI publication:** One-time setup, then automatic via GitHub Actions on version tag.

The toolkit does not need to be complete to be published with the paper.
It needs to be correct for the GKVK demo and installable in 2 commands.
Extensibility is built in from the start; completeness comes later.
