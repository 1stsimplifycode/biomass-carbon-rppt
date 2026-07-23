import sys
from pathlib import Path

# Tier 1 tests exercise only core/ (plain numpy/scipy/sklearn/opencv/
# scikit-image, zero QGIS dependency) -- add the plugin package root to
# sys.path so tests can `from core.xxx import ...` the same way the plugin's
# own modules do via relative imports, without needing qgis.core installed.
PLUGIN_ROOT = Path(__file__).resolve().parents[1] / "rppt_diagnostics"
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))
