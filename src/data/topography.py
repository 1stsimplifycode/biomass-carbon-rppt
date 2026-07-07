"""
Topographic feature derivation from SRTM DEM.

Computed features:
  1. Elevation   (m above sea level)
  2. Slope       (degrees)
  3. Aspect      (degrees, clockwise from N)
  4. Profile Curvature  (second derivative in flow direction)
  5. Plan Curvature     (second derivative perpendicular to flow)
  6. Roughness   (std of elevation in 3x3 window)
  7. TWI         (ln(a / tan(beta)), Beven & Kirkby 1979)
  8. Hillshade   (illumination model, sun el=45 deg, az=315 deg)

References:
  Zevenbergen & Thorne (1987) Earth Surface Processes and Landforms 12(1):47-56
  Beven & Kirkby (1979) Hydrology Research 10(1-2):43-70
  Burrough & McDonnell (1998) Principles of GIS — curvature formulae
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

import numpy as np
from scipy.ndimage import uniform_filter

try:
    import rasterio
    from rasterio.crs import CRS
    from rasterio.transform import from_bounds
    from rasterio.warp import reproject, Resampling
    RASTERIO_OK = True
except ImportError:
    RASTERIO_OK = False


# ─────────────────────────────────────────────────────────────────────────────
# I/O helpers
# ─────────────────────────────────────────────────────────────────────────────

def load_srtm_hgt(path: str | Path):
    """
    Load a SRTM .hgt binary file (3601×3601, big-endian int16).

    HGT row ordering: starts from the NORTH edge (row 0 = latitude of tile + 1
    degree) and proceeds south. We flip vertically so row 0 = south edge, which
    matches conventional raster north-up conventions after setting the transform.

    Returns:
        dem  : float32 (3601, 3601), elevation in metres (nodata -32768 → nan)
        transform : rasterio.transform.Affine for WGS84 source
        epsg : 4326
    """
    path = Path(path)
    raw = np.fromfile(path, dtype=">i2").reshape(3601, 3601).astype(np.float32)
    raw[raw == -32768] = np.nan

    # Parse tile from filename, e.g. N13E077
    stem = path.stem.upper()
    lat_sign = 1 if stem[0] == "N" else -1
    lon_sign = 1 if stem[3] == "E" else -1
    lat0 = lat_sign * int(stem[1:3])
    lon0 = lon_sign * int(stem[4:7])

    # HGT row-0 is the NORTH edge; flip so row-0 becomes south
    dem = np.flipud(raw)

    if RASTERIO_OK:
        from rasterio.transform import from_bounds
        cell = 1.0 / 3600.0  # 1 arcsecond
        # After flipud, south-west corner = (lon0, lat0)
        transform = from_bounds(lon0, lat0, lon0 + 1.0, lat0 + 1.0, 3601, 3601)
    else:
        transform = None

    return dem, transform, 4326


def clip_to_extent(
    dem: np.ndarray,
    dem_transform,
    target_transform,
    target_shape: Tuple[int, int],
    target_epsg: int,
    src_epsg: int = 4326,
) -> np.ndarray:
    """
    Reproject DEM from src_epsg to target_epsg and resample to target_shape.

    Returns float32 array (H, W) aligned with the target image.
    """
    if not RASTERIO_OK:
        raise RuntimeError("rasterio required for clip_to_extent")

    H, W = target_shape
    dst = np.full((H, W), np.nan, dtype=np.float32)

    src_crs = CRS.from_epsg(src_epsg)
    dst_crs = CRS.from_epsg(target_epsg)

    reproject(
        source=dem,
        destination=dst,
        src_transform=dem_transform,
        src_crs=src_crs,
        dst_transform=target_transform,
        dst_crs=dst_crs,
        resampling=Resampling.bilinear,
        src_nodata=np.nan,
        dst_nodata=np.nan,
    )
    return dst


# ─────────────────────────────────────────────────────────────────────────────
# Terrain derivatives
# ─────────────────────────────────────────────────────────────────────────────

def compute_slope_aspect(
    dem_m: np.ndarray, cell_size_m: float
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Compute slope (degrees) and aspect (degrees clockwise from N).

    Uses central finite differences via np.gradient.
    """
    dz_dy, dz_dx = np.gradient(dem_m, cell_size_m)  # (row=y, col=x)
    slope_rad = np.arctan(np.sqrt(dz_dx**2 + dz_dy**2))
    slope_deg = np.degrees(slope_rad).astype(np.float32)

    # Aspect: 0 = N, 90 = E, 180 = S, 270 = W
    aspect_rad = np.arctan2(dz_dx, -dz_dy)  # clockwise from north
    aspect_deg = (np.degrees(aspect_rad) % 360).astype(np.float32)

    return slope_deg, aspect_deg


def compute_curvature(
    dem_m: np.ndarray, cell_size_m: float
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Profile and plan curvature via second-order finite differences
    (Zevenbergen & Thorne 1987).

    Returns:
        profile_curv : curvature in the direction of steepest slope (concave < 0)
        plan_curv    : curvature perpendicular to flow (convergent < 0)
    """
    c = cell_size_m
    # First derivatives
    dz_dy, dz_dx = np.gradient(dem_m, c)
    # Second derivatives
    d2z_dx2 = np.gradient(dz_dx, c)[1]
    d2z_dy2 = np.gradient(dz_dy, c)[0]
    d2z_dxy = np.gradient(dz_dx, c)[0]  # cross-derivative

    p = dz_dx
    q = dz_dy
    denom = (p**2 + q**2 + 1e-10)

    profile_curv = -(
        p**2 * d2z_dx2 + 2 * p * q * d2z_dxy + q**2 * d2z_dy2
    ) / (denom * np.sqrt(denom + 1e-10))

    plan_curv = (
        q**2 * d2z_dx2 - 2 * p * q * d2z_dxy + p**2 * d2z_dy2
    ) / (denom * np.sqrt(denom + 1e-10))

    return profile_curv.astype(np.float32), plan_curv.astype(np.float32)


def compute_roughness(dem_m: np.ndarray, window: int = 3) -> np.ndarray:
    """
    Terrain roughness = standard deviation of elevation within a moving window.
    Uses scipy uniform_filter for mean, then derives std.
    """
    mean = uniform_filter(dem_m.astype(np.float64), size=window)
    mean_sq = uniform_filter(dem_m.astype(np.float64) ** 2, size=window)
    var = np.maximum(mean_sq - mean**2, 0.0)
    return np.sqrt(var).astype(np.float32)


def compute_twi(slope_deg: np.ndarray, cell_size_m: float) -> np.ndarray:
    """
    Topographic Wetness Index: TWI = ln(a / tan(beta)).

    a   = upstream contributing area (approximated as cell_size_m² for flat terrain
          when flow accumulation is unavailable)
    beta = slope in radians, clamped to avoid division by zero.

    Note: Without a flow accumulation raster this is a simplified form, still
    useful as a relative wetness proxy.
    """
    slope_rad = np.radians(slope_deg.astype(np.float64))
    tan_beta = np.maximum(np.tan(slope_rad), 1e-6)
    a = cell_size_m ** 2  # unit catchment area
    twi = np.log(a / tan_beta)
    return twi.astype(np.float32)


def compute_hillshade(
    dem_m: np.ndarray,
    cell_size_m: float,
    sun_elevation: float = 45.0,
    sun_azimuth: float = 315.0,
) -> np.ndarray:
    """
    Hillshade (0–255 uint8, normalised to [0,1] float32).

    sun_elevation: degrees above horizon
    sun_azimuth  : degrees clockwise from N (315 = NW illumination)
    """
    zenith_rad  = np.radians(90.0 - sun_elevation)
    azimuth_rad = np.radians(360.0 - sun_azimuth + 90.0)  # math convention

    dz_dy, dz_dx = np.gradient(dem_m.astype(np.float64), cell_size_m)
    slope_rad = np.arctan(np.sqrt(dz_dx**2 + dz_dy**2))
    aspect_rad = np.arctan2(dz_dx, -dz_dy)

    hs = (
        np.cos(zenith_rad) * np.cos(slope_rad)
        + np.sin(zenith_rad) * np.sin(slope_rad) * np.cos(azimuth_rad - aspect_rad)
    )
    hs = np.clip(hs, 0, 1)
    return hs.astype(np.float32)


# ─────────────────────────────────────────────────────────────────────────────
# Composite extractor
# ─────────────────────────────────────────────────────────────────────────────

TOPO_FEATURE_NAMES = [
    "elevation_m",
    "slope_deg",
    "aspect_deg",
    "profile_curvature",
    "plan_curvature",
    "roughness_m",
    "twi",
    "hillshade",
]


def compute_all_topographic_features(
    dem_m: np.ndarray,
    cell_size_m: float,
) -> Tuple[np.ndarray, List[str]]:
    """
    Compute all 8 topographic features from a DEM.

    Args:
        dem_m       : 2-D float32 elevation array in metres
        cell_size_m : pixel size in metres

    Returns:
        stack : float32 (H, W, 8) — one channel per feature
        names : list of 8 feature name strings
    """
    # Fill NaN holes with median before derivatives
    med = float(np.nanmedian(dem_m))
    dem_filled = np.where(np.isnan(dem_m), med, dem_m).astype(np.float32)

    slope, aspect = compute_slope_aspect(dem_filled, cell_size_m)
    prof_curv, plan_curv = compute_curvature(dem_filled, cell_size_m)
    roughness = compute_roughness(dem_filled)
    twi = compute_twi(slope, cell_size_m)
    hillshade = compute_hillshade(dem_filled, cell_size_m)

    stack = np.stack(
        [dem_filled, slope, aspect, prof_curv, plan_curv, roughness, twi, hillshade],
        axis=-1,
    )
    return stack, TOPO_FEATURE_NAMES
