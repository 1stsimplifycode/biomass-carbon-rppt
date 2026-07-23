"""
Check for the packages the vendored core/ needs that QGIS's bundled Python
does NOT ship by default (verified empirically against QGIS 3.44.11:
numpy/scipy/matplotlib/osgeo.gdal are already present; scikit-learn and
opencv-python-headless are not).

scikit-image was in an earlier design draft but is NOT actually imported
anywhere in core/, adapters/, or algorithms/ (verified by grepping this
plugin's own source) -- core/geometry.py uses scipy.spatial.ConvexHull
instead of skimage.measure.regionprops (the plugin computes geometry from
polygon vertices, not a raster mask, so it never needed skimage). Removed
from the required list rather than installed-but-unused, which only adds
install-failure surface for no benefit (this was found the hard way: this
plugin's first real end-to-end test run on a disk-space-constrained machine
made every extra megabyte of install matter).

Deliberately excludes xgboost/lightgbm/shap/streamlit/plotly -- not needed
for the Ridge-only on-demand diagnostic path (see qgis_plugin/rppt_diagnostics/requirements.txt).

No qgis.core import here -- this module is plain importlib and testable
without QGIS installed, unlike adapters/vector_adapter.py.

IMPORTANT: a bare `import sklearn` (or `import cv2`) can succeed even when a
specific compiled submodule it needs actually fails to load -- observed
directly on this project: `import sklearn` passed, but
`from sklearn.linear_model import Ridge` (used by algorithms/
run_diagnostic_algorithm.py) raised "ImportError: DLL load failed ... An
Application Control policy has blocked this file" when the package had been
pip-installed to a per-user site-packages directory not trusted by the
machine's Windows Application Control policy. check_dependencies() therefore
imports the SPECIFIC submodules/functions the plugin actually calls, not
just the top-level package.
"""

from __future__ import annotations

from typing import Dict, List, Tuple

# (import name, pip package name) -- import name is only used for
# display/messages now; the functional probes below are more specific.
REQUIRED_PACKAGES: List[Tuple[str, str]] = [
    ("numpy", "numpy"),
    ("scipy", "scipy"),
    ("matplotlib", "matplotlib"),
    ("sklearn", "scikit-learn"),
    ("cv2", "opencv-python-headless"),
]

# Packages QGIS is expected to ship already; pip should never touch these
# (force-reinstalling numpy/scipy under QGIS's Python risks breaking QGIS's
# own raster stack -- see adapters/dependency_check.py callers).
DO_NOT_REINSTALL = {"numpy", "scipy", "matplotlib"}

# Packages this dependency-check flow is allowed to pip install.
INSTALLABLE = [(name, pkg) for name, pkg in REQUIRED_PACKAGES if name not in DO_NOT_REINSTALL]


def _probe(import_name: str) -> bool:
    """Actually exercise the specific pieces this plugin calls, not just the
    top-level package import (see module docstring for why that's not enough)."""
    try:
        if import_name == "numpy":
            import numpy  # noqa: F401
        elif import_name == "scipy":
            from scipy.spatial import ConvexHull  # noqa: F401
        elif import_name == "matplotlib":
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt  # noqa: F401
        elif import_name == "sklearn":
            from sklearn.ensemble import RandomForestRegressor  # noqa: F401
            from sklearn.linear_model import Ridge  # noqa: F401
            from sklearn.model_selection import KFold, cross_val_predict, cross_val_score  # noqa: F401
            from sklearn.pipeline import Pipeline  # noqa: F401
            from sklearn.preprocessing import StandardScaler  # noqa: F401
        elif import_name == "cv2":
            import cv2
            # Force the compiled extension to actually execute, not just import.
            cv2.getGaborKernel(ksize=(3, 3), sigma=1.0, theta=0.0, lambd=3.0, gamma=0.5)
        else:
            import importlib
            importlib.import_module(import_name)
        return True
    except Exception:
        return False


def check_dependencies() -> Dict[str, bool]:
    """Return {import_name: is_functional} for every required package."""
    return {import_name: _probe(import_name) for import_name, _pkg in REQUIRED_PACKAGES}


def missing_packages() -> List[Tuple[str, str]]:
    """Return [(import_name, pip_name), ...] for packages not currently importable,
    restricted to packages this flow is allowed to install (never numpy/scipy/matplotlib)."""
    status = check_dependencies()
    missing = [(name, pkg) for name, pkg in INSTALLABLE if not status.get(name, False)]
    always_present_missing = [name for name, _ in REQUIRED_PACKAGES
                               if name in DO_NOT_REINSTALL and not status.get(name, False)]
    if always_present_missing:
        raise RuntimeError(
            f"{always_present_missing} are missing or non-functional in this Python "
            f"environment. These are expected to ship with QGIS itself and this plugin will "
            f"not attempt to install them (risk of breaking QGIS's own raster stack) -- "
            f"something unusual about this QGIS installation needs investigation first."
        )
    return missing
