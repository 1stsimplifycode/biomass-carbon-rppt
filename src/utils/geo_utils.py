"""
Geospatial utility functions for raster I/O, reprojection, and index computation.
"""
from pathlib import Path
from typing import Optional, Tuple

import numpy as np

try:
    import rasterio
    from rasterio.warp import calculate_default_transform, reproject, Resampling
    from rasterio.mask import mask as rio_mask
    RASTERIO_AVAILABLE = True
except ImportError:
    RASTERIO_AVAILABLE = False

try:
    import geopandas as gpd
    from shapely.geometry import mapping
    GEOPANDAS_AVAILABLE = True
except ImportError:
    GEOPANDAS_AVAILABLE = False


def compute_ndvi(red: np.ndarray, nir: np.ndarray, eps: float = 1e-8) -> np.ndarray:
    """Normalized Difference Vegetation Index."""
    red = red.astype(np.float32)
    nir = nir.astype(np.float32)
    return (nir - red) / (nir + red + eps)


def compute_evi(
    red: np.ndarray,
    nir: np.ndarray,
    blue: np.ndarray,
    G: float = 2.5,
    C1: float = 6.0,
    C2: float = 7.5,
    L: float = 1.0,
    eps: float = 1e-8,
) -> np.ndarray:
    """Enhanced Vegetation Index."""
    red = red.astype(np.float32)
    nir = nir.astype(np.float32)
    blue = blue.astype(np.float32)
    denom = nir + C1 * red - C2 * blue + L + eps
    return G * (nir - red) / denom


def compute_exg(red: np.ndarray, green: np.ndarray, blue: np.ndarray) -> np.ndarray:
    """Excess Green index for RGB-only imagery (NDVI proxy)."""
    r = red.astype(np.float32)
    g = green.astype(np.float32)
    b = blue.astype(np.float32)
    total = r + g + b + 1e-8
    return 2 * g / total - r / total - b / total


def reproject_raster(
    src_path: str,
    dst_path: str,
    dst_crs: str = "EPSG:4326",
    resampling: str = "bilinear",
) -> None:
    """Reproject a raster to a target CRS."""
    if not RASTERIO_AVAILABLE:
        raise ImportError("rasterio is required for reprojection")

    resamp = getattr(Resampling, resampling)
    with rasterio.open(src_path) as src:
        transform, width, height = calculate_default_transform(
            src.crs, dst_crs, src.width, src.height, *src.bounds
        )
        kwargs = src.meta.copy()
        kwargs.update(
            crs=dst_crs,
            transform=transform,
            width=width,
            height=height,
        )
        Path(dst_path).parent.mkdir(parents=True, exist_ok=True)
        with rasterio.open(dst_path, "w", **kwargs) as dst:
            for i in range(1, src.count + 1):
                reproject(
                    source=rasterio.band(src, i),
                    destination=rasterio.band(dst, i),
                    src_transform=src.transform,
                    src_crs=src.crs,
                    dst_transform=transform,
                    dst_crs=dst_crs,
                    resampling=resamp,
                )


def read_raster_as_array(path: str) -> Tuple[np.ndarray, dict]:
    """Read raster and return (array [C,H,W], profile dict)."""
    if not RASTERIO_AVAILABLE:
        raise ImportError("rasterio is required")
    with rasterio.open(path) as src:
        arr = src.read()  # (bands, H, W)
        profile = src.profile
    return arr.astype(np.float32), profile


def save_raster(array: np.ndarray, profile: dict, path: str) -> None:
    """Save numpy array as GeoTIFF using a profile dict."""
    if not RASTERIO_AVAILABLE:
        raise ImportError("rasterio is required")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    if array.ndim == 2:
        array = array[np.newaxis, ...]
    profile.update(count=array.shape[0], dtype=array.dtype)
    with rasterio.open(path, "w", **profile) as dst:
        dst.write(array)


def clip_raster_by_geometry(
    src_path: str, geometry, dst_path: Optional[str] = None
) -> Tuple[np.ndarray, dict]:
    """Clip raster to a Shapely geometry."""
    if not RASTERIO_AVAILABLE:
        raise ImportError("rasterio is required")
    with rasterio.open(src_path) as src:
        out_image, out_transform = rio_mask(src, [mapping(geometry)], crop=True)
        out_profile = src.profile.copy()
        out_profile.update(
            height=out_image.shape[1],
            width=out_image.shape[2],
            transform=out_transform,
        )
    if dst_path:
        save_raster(out_image, out_profile, dst_path)
    return out_image, out_profile


def pixel_area_m2(transform) -> float:
    """Return area of one pixel in m² given an affine transform."""
    return abs(transform.a * transform.e)
