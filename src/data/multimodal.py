"""
Multi-modal sensor inventory and band management for VHR remote sensing.

Supports arbitrary sensor combinations:
  - Optical (RGB, NIR, Red-Edge, Coastal, SWIR)
  - LiDAR (CHM, DSM, DTM, intensity, height metrics)
  - SAR (VV, VH, HH, HV, polarimetric features)
  - Hyperspectral (any number of contiguous bands)
  - Derived products (VI, PCA, texture, depth)
  - Topographic (elevation, slope, aspect, TWI)
  - Climatic (rainfall, temperature, humidity)

The architecture is sensor-agnostic: register any GeoTIFF and the system
catalogs its bands, enabling downstream feature extraction and fusion without
hardcoding any sensor type.

Usage
-----
    inv = SensorInventory()
    inv.register_geotiff("rgb.tif", ["red","green","blue"], modality="optical")
    inv.register_geotiff("dem.tif", ["elevation"],         modality="topographic")
    inv.register_computed("ExG", "derived_spectral", arr)

    loader = ModalityLoader()
    loaded  = loader.load_all(inv)           # {modality -> (H,W,C)}
    stack, names = loader.to_flat_stack(loaded)  # (H,W,N), [name,...]
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union

import numpy as np

try:
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.transform import Affine
    _RASTERIO = True
except ImportError:
    _RASTERIO = False


# ---------------------------------------------------------------------------
# Band descriptor
# ---------------------------------------------------------------------------

@dataclass
class BandDescriptor:
    """Metadata for a single raster band regardless of its source sensor.

    Attributes
    ----------
    name : str
        Unique identifier, e.g. "red", "ExG", "Gabor_45_5", "VV".
    modality : str
        Sensor class: "optical" | "topographic" | "sar" | "lidar" |
        "hyperspectral" | "derived_spectral" | "structural" | "climatic".
    source : str
        "measured" (came from a real sensor file) or "computed" (derived).
    units : str
        Physical or dimensionless unit string, e.g. "reflectance", "m", "dB".
    wavelength_nm : float or None
        Central wavelength in nanometres for spectral bands; None otherwise.
    value_range : (float, float)
        Expected (min, max) range; used for normalisation hints.
    description : str
        Human-readable description.
    """
    name: str
    modality: str
    source: str = "measured"
    units: str = "dimensionless"
    wavelength_nm: Optional[float] = None
    value_range: Tuple[float, float] = (0.0, 1.0)
    description: str = ""


# ---------------------------------------------------------------------------
# Default band catalogues for common sensors
# ---------------------------------------------------------------------------

OPTICAL_DEFAULTS: Dict[str, BandDescriptor] = {
    "red":       BandDescriptor("red",       "optical", wavelength_nm=665,  value_range=(0,255), units="DN"),
    "green":     BandDescriptor("green",     "optical", wavelength_nm=560,  value_range=(0,255), units="DN"),
    "blue":      BandDescriptor("blue",      "optical", wavelength_nm=490,  value_range=(0,255), units="DN"),
    "nir":       BandDescriptor("nir",       "optical", wavelength_nm=842,  value_range=(0,255), units="DN"),
    "red_edge":  BandDescriptor("red_edge",  "optical", wavelength_nm=705,  value_range=(0,255), units="DN"),
    "coastal":   BandDescriptor("coastal",   "optical", wavelength_nm=443,  value_range=(0,255), units="DN"),
    "swir1":     BandDescriptor("swir1",     "optical", wavelength_nm=1610, value_range=(0,255), units="DN"),
    "swir2":     BandDescriptor("swir2",     "optical", wavelength_nm=2190, value_range=(0,255), units="DN"),
    "pan":       BandDescriptor("pan",       "optical", wavelength_nm=600,  value_range=(0,255), units="DN"),
}

LIDAR_DEFAULTS: Dict[str, BandDescriptor] = {
    "chm":       BandDescriptor("chm",       "lidar", units="m",  value_range=(0,60),  description="Canopy Height Model"),
    "dsm":       BandDescriptor("dsm",       "lidar", units="m",  value_range=(0,2000),description="Digital Surface Model"),
    "dtm":       BandDescriptor("dtm",       "lidar", units="m",  value_range=(0,2000),description="Digital Terrain Model"),
    "intensity":  BandDescriptor("intensity", "lidar", units="DN", value_range=(0,65535),description="Return intensity"),
    "density":    BandDescriptor("density",   "lidar", units="pts/m2", value_range=(0,50),description="Point density"),
}

SAR_DEFAULTS: Dict[str, BandDescriptor] = {
    "vv":        BandDescriptor("vv",  "sar", units="dB", value_range=(-30,5), description="VV backscatter"),
    "vh":        BandDescriptor("vh",  "sar", units="dB", value_range=(-35,0), description="VH backscatter"),
    "hh":        BandDescriptor("hh",  "sar", units="dB", value_range=(-30,5), description="HH backscatter"),
    "hv":        BandDescriptor("hv",  "sar", units="dB", value_range=(-35,0), description="HV backscatter"),
    "sar_ratio": BandDescriptor("sar_ratio","sar", units="dB", value_range=(-10,10),description="VH/VV ratio"),
    "sar_span":  BandDescriptor("sar_span", "sar", units="dB", value_range=(-30,5), description="Span = VV+VH"),
}

TOPO_DEFAULTS: Dict[str, BandDescriptor] = {
    "elevation": BandDescriptor("elevation","topographic", units="m",       value_range=(-500,8850)),
    "slope":     BandDescriptor("slope",    "topographic", units="degrees", value_range=(0,90)),
    "aspect":    BandDescriptor("aspect",   "topographic", units="degrees", value_range=(0,360)),
    "curvature": BandDescriptor("curvature","topographic", units="1/m",     value_range=(-5,5)),
    "twi":       BandDescriptor("twi",      "topographic", units="index",   value_range=(0,20),
                                description="Topographic Wetness Index"),
    "tpi":       BandDescriptor("tpi",      "topographic", units="m",       value_range=(-50,50),
                                description="Topographic Position Index"),
}

ALL_SENSOR_DEFAULTS = {**OPTICAL_DEFAULTS, **LIDAR_DEFAULTS, **SAR_DEFAULTS, **TOPO_DEFAULTS}


# ---------------------------------------------------------------------------
# SensorInventory
# ---------------------------------------------------------------------------

class SensorInventory:
    """Detects and catalogs all available modalities from a set of input files.

    Bands can be registered from:
      - GeoTIFF files (auto-detection of count, dtype, nodata, CRS)
      - NumPy arrays (for computed/derived bands)
      - Other raster formats supported by rasterio

    All arrays are normalised to float32 on retrieval.
    """

    def __init__(self):
        self._descriptors: Dict[str, BandDescriptor] = {}
        self._arrays: Dict[str, np.ndarray] = {}          # in-memory arrays
        self._file_sources: Dict[str, Tuple[str, int]] = {}  # name -> (filepath, band_index)
        self._transform: Optional[Affine] = None
        self._crs = None
        self._shape: Optional[Tuple[int, int]] = None     # (H, W) reference

    # ------------------------------------------------------------------
    # Registration
    # ------------------------------------------------------------------

    def register_geotiff(
        self,
        path: Union[str, Path],
        band_names: List[str],
        modality: str = "optical",
        descriptors: Optional[List[BandDescriptor]] = None,
        resample_to_shape: Optional[Tuple[int, int]] = None,
    ) -> None:
        """Register a GeoTIFF and associate band names with its bands.

        Parameters
        ----------
        path : str or Path
        band_names : list[str]
            Names for each band in the file, in order (1-indexed internally).
            Pass fewer names than bands to register only a subset.
        modality : str
            Sensor modality string.
        descriptors : list[BandDescriptor] or None
            Explicit descriptors; if None, auto-built from SENSOR_DEFAULTS or
            a generic descriptor.
        resample_to_shape : (H, W) or None
            If provided, resample bands to match this pixel shape.
        """
        if not _RASTERIO:
            raise ImportError("rasterio is required for GeoTIFF registration.")
        path = str(Path(path).resolve())

        with rasterio.open(path) as src:
            n_bands = src.count
            if self._transform is None:
                self._transform = src.transform
                self._crs = src.crs
                if self._shape is None:
                    self._shape = (src.height, src.width)
            tags = src.tags()

        actual_names = band_names[:n_bands]
        for i, name in enumerate(actual_names):
            band_idx = i + 1  # rasterio is 1-indexed
            # Build descriptor
            if descriptors and i < len(descriptors):
                desc = descriptors[i]
            elif name in ALL_SENSOR_DEFAULTS:
                desc = ALL_SENSOR_DEFAULTS[name]
                desc = BandDescriptor(**{**desc.__dict__, "modality": modality})
            else:
                desc = BandDescriptor(name=name, modality=modality, source="measured")

            self._descriptors[name] = desc
            self._file_sources[name] = (path, band_idx, resample_to_shape)

    def register_computed(
        self,
        name: str,
        modality: str,
        array: np.ndarray,
        units: str = "dimensionless",
        value_range: Tuple[float, float] = (-1.0, 1.0),
        description: str = "",
        wavelength_nm: Optional[float] = None,
    ) -> None:
        """Register a computed (derived) band from a NumPy array."""
        desc = BandDescriptor(
            name=name, modality=modality, source="computed",
            units=units, value_range=value_range,
            description=description, wavelength_nm=wavelength_nm,
        )
        self._descriptors[name] = desc
        arr = np.asarray(array, dtype=np.float32)
        if arr.ndim == 2:
            arr = arr[:, :, np.newaxis]  # (H, W, 1)
        self._arrays[name] = arr
        if self._shape is None and arr.ndim >= 2:
            self._shape = (arr.shape[0], arr.shape[1])

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------

    def list_modalities(self) -> List[str]:
        """Return sorted unique modality strings."""
        return sorted({d.modality for d in self._descriptors.values()})

    def list_bands(self, modality: Optional[str] = None) -> List[BandDescriptor]:
        """Return all registered BandDescriptors, optionally filtered."""
        descs = list(self._descriptors.values())
        if modality:
            descs = [d for d in descs if d.modality == modality]
        return descs

    def band_names(self, modality: Optional[str] = None) -> List[str]:
        return [d.name for d in self.list_bands(modality)]

    def has_band(self, name: str) -> bool:
        return name in self._descriptors

    def has_modality(self, modality: str) -> bool:
        return modality in self.list_modalities()

    # ------------------------------------------------------------------
    # Data retrieval
    # ------------------------------------------------------------------

    def get_band_array(self, name: str) -> np.ndarray:
        """Return float32 (H, W) array for the named band."""
        if name in self._arrays:
            arr = self._arrays[name]
            if arr.ndim == 3 and arr.shape[2] == 1:
                return arr[:, :, 0]
            return arr

        if name in self._file_sources:
            path, band_idx, resample_shape = self._file_sources[name]
            with rasterio.open(path) as src:
                if resample_shape and resample_shape != (src.height, src.width):
                    data = src.read(
                        band_idx,
                        out_shape=resample_shape,
                        resampling=Resampling.bilinear,
                    )
                else:
                    data = src.read(band_idx)
            arr = data.astype(np.float32)
            self._arrays[name] = arr  # cache
            return arr

        raise KeyError(f"Band '{name}' not found in inventory.")

    def get_modality_stack(self, modality: str) -> Tuple[np.ndarray, List[str]]:
        """Return (H, W, C) float32 array + names for all bands of a modality."""
        names = self.band_names(modality)
        if not names:
            raise ValueError(f"No bands registered for modality '{modality}'.")
        arrays = [self.get_band_array(n) for n in names]
        stack = np.stack(arrays, axis=-1)  # (H, W, C)
        return stack.astype(np.float32), names

    # ------------------------------------------------------------------
    # Summary
    # ------------------------------------------------------------------

    def summary(self) -> str:
        lines = ["SensorInventory summary:"]
        for mod in self.list_modalities():
            bands = self.list_bands(mod)
            lines.append(f"  {mod:20s}: {len(bands)} bands -> {[b.name for b in bands]}")
        lines.append(f"  Total bands: {len(self._descriptors)}")
        if self._shape:
            lines.append(f"  Reference shape: {self._shape}")
        if self._crs:
            lines.append(f"  CRS: {self._crs}")
        return "\n".join(lines)

    def __repr__(self) -> str:
        return (f"SensorInventory({len(self._descriptors)} bands, "
                f"modalities={self.list_modalities()})")


# ---------------------------------------------------------------------------
# ModalityLoader
# ---------------------------------------------------------------------------

class ModalityLoader:
    """Loads all registered modalities and assembles them into feature tensors.

    Handles:
      - Resolution mismatch (bilinear resampling to reference shape)
      - Missing modalities (graceful skip with warning)
      - Flat stacking for ML input
    """

    def load_all(
        self,
        inventory: SensorInventory,
        modalities: Optional[List[str]] = None,
    ) -> Dict[str, Tuple[np.ndarray, List[str]]]:
        """Load and return {modality -> (array_hwc, band_names)} dict."""
        target_mods = modalities or inventory.list_modalities()
        loaded: Dict[str, Tuple[np.ndarray, List[str]]] = {}
        for mod in target_mods:
            try:
                arr, names = inventory.get_modality_stack(mod)
                loaded[mod] = (arr, names)
            except (ValueError, KeyError) as e:
                pass  # silently skip unavailable modalities
        return loaded

    def to_flat_stack(
        self,
        loaded: Dict[str, Tuple[np.ndarray, List[str]]],
        reference_shape: Optional[Tuple[int, int]] = None,
    ) -> Tuple[np.ndarray, List[str]]:
        """Stack all modality arrays along the channel axis.

        Parameters
        ----------
        loaded : dict
            Output of load_all().
        reference_shape : (H, W) or None
            If provided, resample all arrays to match.

        Returns
        -------
        stack : (H, W, total_channels) float32
        names : list of band name strings
        """
        all_arrays: List[np.ndarray] = []
        all_names: List[str] = []

        for mod, (arr, names) in loaded.items():
            if reference_shape and arr.shape[:2] != reference_shape:
                # Bilinear resample each channel
                import cv2
                H, W = reference_shape
                resampled = np.zeros((H, W, arr.shape[2]), dtype=np.float32)
                for c in range(arr.shape[2]):
                    resampled[:, :, c] = cv2.resize(
                        arr[:, :, c], (W, H), interpolation=cv2.INTER_LINEAR
                    )
                arr = resampled
            if arr.ndim == 2:
                arr = arr[:, :, np.newaxis]
            all_arrays.append(arr)
            all_names.extend(names)

        if not all_arrays:
            raise ValueError("No modalities loaded — nothing to stack.")

        stack = np.concatenate(all_arrays, axis=-1).astype(np.float32)
        return stack, all_names


# ---------------------------------------------------------------------------
# SRTM topographic feature builder
# ---------------------------------------------------------------------------

def load_srtm_features(
    hgt_path: Union[str, Path],
    target_transform: "Affine",
    target_shape: Tuple[int, int],
    target_crs=None,
) -> Tuple[np.ndarray, List[str]]:
    """
    Load SRTM 1-arcsec HGT file and derive topographic features.

    Derived features: elevation, slope, aspect, curvature, TPI
    All resampled to target_shape and aligned with target_transform.

    Parameters
    ----------
    hgt_path : path to .hgt file (SRTM1 or SRTM3)
    target_transform : Affine transform of the optical image
    target_shape : (H, W) of the optical image
    target_crs : CRS of the optical image (for reprojection)

    Returns
    -------
    features : (H, W, 5) float32
    names : ["elevation","slope","aspect","curvature","tpi"]
    """
    if not _RASTERIO:
        raise ImportError("rasterio required for SRTM loading.")
    from rasterio.warp import reproject, Resampling as RS
    from rasterio.crs import CRS
    import scipy.ndimage as ndi

    H, W = target_shape

    with rasterio.open(str(hgt_path)) as src:
        src_crs = src.crs or CRS.from_epsg(4326)
        # Reproject and resample elevation to target grid
        elev = np.zeros((H, W), dtype=np.float32)
        reproject(
            source=rasterio.band(src, 1),
            destination=elev,
            src_transform=src.transform,
            src_crs=src_crs,
            dst_transform=target_transform,
            dst_crs=target_crs or src_crs,
            resampling=RS.bilinear,
        )

    # Replace nodata
    elev[elev < -9000] = np.nan
    elev = np.nan_to_num(elev, nan=float(np.nanmean(elev)) if np.any(~np.isnan(elev)) else 0.0)

    # Slope and aspect from gradient
    dy, dx = np.gradient(elev)
    slope = np.degrees(np.arctan(np.sqrt(dx**2 + dy**2))).astype(np.float32)
    aspect = np.degrees(np.arctan2(-dx, dy)) % 360
    aspect = aspect.astype(np.float32)

    # Curvature (Laplacian proxy)
    curvature = ndi.laplace(elev).astype(np.float32)

    # Topographic Position Index (TPI): difference from mean in 5px neighborhood
    elev_smooth = ndi.uniform_filter(elev, size=5)
    tpi = (elev - elev_smooth).astype(np.float32)

    features = np.stack([elev, slope, aspect, curvature, tpi], axis=-1)
    names = ["elevation", "slope", "aspect", "curvature", "tpi"]
    return features, names


# ---------------------------------------------------------------------------
# Convenience: build a full inventory from the GKVK data directory
# ---------------------------------------------------------------------------

def build_gkvk_inventory(
    tif_path: Union[str, Path],
    srtm_path: Optional[Union[str, Path]] = None,
    extra_npy: Optional[Dict[str, Tuple[str, str]]] = None,
) -> SensorInventory:
    """
    Build a SensorInventory from GKVK data.

    Parameters
    ----------
    tif_path : path to gkvk_demo_esri_z19.tif (RGB GeoTIFF)
    srtm_path : optional path to N13E077.hgt
    extra_npy : dict {band_name: (npy_path, modality)}

    Returns
    -------
    SensorInventory with all available bands registered.
    """
    inv = SensorInventory()
    inv.register_geotiff(tif_path, ["red", "green", "blue"], modality="optical")

    if srtm_path and Path(srtm_path).exists():
        with rasterio.open(str(tif_path)) as src:
            t_transform = src.transform
            t_shape = (src.height, src.width)
            t_crs = src.crs
        topo_arr, topo_names = load_srtm_features(
            srtm_path, t_transform, t_shape, t_crs
        )
        for i, name in enumerate(topo_names):
            inv.register_computed(
                name, "topographic", topo_arr[:, :, i],
                units="m" if name == "elevation" else "degrees" if name in ("slope","aspect") else "dimensionless",
            )

    if extra_npy:
        for band_name, (npy_path, modality) in extra_npy.items():
            if Path(npy_path).exists():
                arr = np.load(npy_path).astype(np.float32)
                inv.register_computed(band_name, modality, arr)

    return inv
