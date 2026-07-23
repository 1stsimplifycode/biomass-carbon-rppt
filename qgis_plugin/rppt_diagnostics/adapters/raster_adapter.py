"""
Raster pixel access via osgeo.gdal (QGIS's own bundled GDAL), not rasterio.

The manuscript pipeline (scripts/extract_multimodal_features.py) uses
rasterio, but QGIS's bundled Python does NOT ship rasterio and already ships
its own GDAL build via osgeo.gdal -- pip-installing rasterio into QGIS's
Python would add a second GDAL binding, the top integration risk flagged
during planning (verified empirically: QGIS 3.44.11's bundled Python has
osgeo.gdal 3.13.0 but no rasterio). osgeo.gdal gives equivalent windowed
pixel access with zero extra install and guaranteed version match.
"""

from __future__ import annotations

from typing import Tuple

import numpy as np

try:
    from osgeo import gdal
    gdal.UseExceptions()
    GDAL_OK = True
except ImportError:
    GDAL_OK = False


class RasterSource:
    """Thin wrapper over a GDAL dataset for windowed RGB patch reads."""

    def __init__(self, path: str):
        if not GDAL_OK:
            raise ImportError("osgeo.gdal is required for RasterSource (should be bundled with QGIS)")
        self.path = path
        self._ds = gdal.Open(path, gdal.GA_ReadOnly)
        if self._ds is None:
            raise ValueError(f"GDAL could not open raster: {path}")
        if self._ds.RasterCount < 3:
            raise ValueError(
                f"Raster {path} has {self._ds.RasterCount} band(s); "
                f"RPPT feature extraction needs >=3 bands (RGB)."
            )
        self.width = self._ds.RasterXSize
        self.height = self._ds.RasterYSize
        self.geotransform = self._ds.GetGeoTransform()
        self.crs_wkt = self._ds.GetProjection()
        gt = self.geotransform
        self._det = gt[1] * gt[5] - gt[2] * gt[4]
        if abs(self._det) < 1e-12:
            raise ValueError(f"Raster {path} has a degenerate geotransform (zero determinant)")

    def world_to_pixel(self, x: float, y: float) -> Tuple[float, float]:
        """Invert the (possibly rotated/sheared) affine geotransform: world (x,y) -> (col,row)."""
        gt = self.geotransform
        dx, dy = x - gt[0], y - gt[3]
        col = (gt[5] * dx - gt[2] * dy) / self._det
        row = (gt[1] * dy - gt[4] * dx) / self._det
        return col, row

    def read_patch_rgb(self, row0: int, col0: int, row1: int, col1: int, min_px: int = 4) -> np.ndarray:
        """
        Windowed read of bands 1-3 as (H, W, 3) uint8/float, clipped to raster
        extent. Returns an empty (0,0,3) array if the clipped window is
        smaller than min_px on either side.
        """
        row0 = max(0, int(row0)); col0 = max(0, int(col0))
        row1 = min(self.height, int(row1)); col1 = min(self.width, int(col1))
        h, w = row1 - row0, col1 - col0
        if h < min_px or w < min_px:
            return np.zeros((0, 0, 3), dtype=np.float32)

        bands = []
        for b in (1, 2, 3):
            band = self._ds.GetRasterBand(b)
            arr = band.ReadAsArray(col0, row0, w, h)
            bands.append(arr)
        patch = np.stack(bands, axis=-1)
        return patch

    def close(self) -> None:
        self._ds = None
