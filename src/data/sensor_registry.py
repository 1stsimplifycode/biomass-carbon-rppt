"""
Sensor Registry — specifications for all known remote sensing platforms.

Every supported sensor is described by:
  - Band names and wavelength centers (nm)
  - Ground sampling distance (m/px)
  - Radiometric resolution (bits)
  - Modality type
  - Derived products feasible from this sensor

When a new sensor file is provided, SensorRegistry.match() identifies it
automatically from band count, dtype, and optional metadata tags.
No core codebase changes needed to support a new sensor — just call register().

Supported modalities:
  optical:        RGB, multispectral, hyperspectral (any visible/NIR/SWIR)
  lidar:          CHM, DSM, DTM, intensity, point density
  sar:            VV, VH, HH, HV, polarimetric decomposition products
  topographic:    DEM-derived (slope, aspect, curvature, TWI, hillshade)
  climate:        gridded climate variables (rainfall, temp, humidity, solar rad)

References:
  DigitalGlobe (2016) WorldView-3 Datasheet.
  ESA (2023) Sentinel-2 Product Specification v14.9.
  ESA (2023) Sentinel-1 Product Specification v3.9.
  USGS (2023) Landsat Collection 2 Product Guide.
  NEON (2023) AOP LiDAR Waveform and Point Cloud Data.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass
class BandSpec:
    """Specification for a single sensor band."""
    name: str
    wavelength_nm: Optional[float]      # None for non-spectral bands
    bandwidth_nm: Optional[float]       # Full-width half-max
    min_val: float = 0.0
    max_val: float = 1.0
    units: str = "reflectance"          # reflectance | DN | m | dB | counts
    description: str = ""


@dataclass
class SensorSpec:
    """Complete specification for a remote sensing sensor."""
    sensor_id: str
    platform: str
    bands: List[BandSpec]
    gsd_m: float                        # or list[float] if per-band
    modality: str                       # optical | lidar | sar | topographic | climate
    radiometric_bits: int = 16
    coverage: str = ""
    reference: str = ""
    feasible_indices: List[str] = field(default_factory=list)

    @property
    def band_names(self) -> List[str]:
        return [b.name for b in self.bands]

    @property
    def n_bands(self) -> int:
        return len(self.bands)

    def has_band(self, name: str) -> bool:
        return name.lower() in [b.name.lower() for b in self.bands]

    def feasible_vegetation_indices(self) -> List[str]:
        """Return all vegetation indices computable from available bands.
        Uses fuzzy matching: a band token is present if any band name contains it.
        e.g. 'B08_nir' matches the 'nir' token.
        """
        bn_full = set(b.name.lower() for b in self.bands)

        def has(token: str) -> bool:
            return any(token in name or name == token for name in bn_full)

        def has_all(*tokens) -> bool:
            return all(has(t) for t in tokens)

        feasible = []
        if has_all("red", "green", "blue"):
            feasible += ["ExG", "GLI", "VARI", "NGRDI", "ExGR", "VEG", "CIVE",
                         "MGRVI", "RGBVI", "TGI", "VDVI", "BI", "SI"]
        if has_all("nir", "red"):
            feasible += ["NDVI", "SAVI", "MSAVI", "TSAVI", "EVI2"]
        if has_all("nir", "red", "blue"):
            feasible += ["EVI"]
        if has_all("nir", "green"):
            feasible += ["GNDVI"]
        if (has_all("red_edge", "red") or has_all("re", "red") or
                any("re" in n and "red" not in n for n in bn_full)):
            feasible += ["NDRE", "CIRe", "IRECI", "S2REI"]
        if has_all("nir", "swir1") or has_all("nir", "swir"):
            feasible += ["NDWI", "NBR"]
        if has_all("swir1", "red") or has_all("swir", "red"):
            feasible += ["SWIR_ratio"]
        if has_all("vv", "vh"):
            feasible += ["SAR_VV_VH_ratio", "SAR_RVI"]
        if has("chm"):
            feasible += ["height_mean", "height_p95", "height_cv", "canopy_cover"]
        if has_all("pri_555", "pri_531"):
            feasible += ["PRI"]
        return list(dict.fromkeys(feasible))  # deduplicate, preserve order


# ============================================================
# SENSOR REGISTRY
# ============================================================

SENSOR_REGISTRY: Dict[str, SensorSpec] = {}


def _rgb(b3: bool = True) -> List[BandSpec]:
    return [
        BandSpec("red",   665.0, 65.0),
        BandSpec("green", 560.0, 60.0),
        BandSpec("blue",  490.0, 60.0),
    ]


def _register():
    global SENSOR_REGISTRY

    # ---- OPTICAL: HIGH RESOLUTION ----------------------------------------

    SENSOR_REGISTRY["ESRI_WorldImagery_Z19"] = SensorSpec(
        sensor_id="ESRI_WorldImagery_Z19",
        platform="Maxar/ESRI XYZ tiles zoom=19",
        bands=[BandSpec("red",665,65), BandSpec("green",560,60), BandSpec("blue",490,60)],
        gsd_m=0.298,
        modality="optical",
        radiometric_bits=8,
        coverage="Global, 0.30m where Maxar WV coverage exists",
        reference="ESRI World Imagery tile service (non-API tile cache)",
        feasible_indices=["ExG","GLI","VARI","NGRDI","TGI","VEG","CIVE","MGRVI","RGBVI","BI","SI"],
    )

    SENSOR_REGISTRY["Maxar_WV3_PAN"] = SensorSpec(
        sensor_id="Maxar_WV3_PAN",
        platform="Maxar WorldView-3",
        bands=[BandSpec("panchromatic", 625.0, 450.0)],
        gsd_m=0.31,
        modality="optical",
        radiometric_bits=11,
        reference="DigitalGlobe (2016) WorldView-3 Datasheet",
    )

    SENSOR_REGISTRY["Maxar_WV3_MS"] = SensorSpec(
        sensor_id="Maxar_WV3_MS",
        platform="Maxar WorldView-3",
        bands=[
            BandSpec("coastal",    425.0, 47.0),
            BandSpec("blue",       480.0, 54.0),
            BandSpec("green",      545.0, 63.0),
            BandSpec("yellow",     605.0, 38.0),
            BandSpec("red",        660.0, 58.0),
            BandSpec("red_edge",   725.0, 48.0),
            BandSpec("nir1",       833.0, 123.0),
            BandSpec("nir2",       950.0, 120.0),
        ],
        gsd_m=1.24,
        modality="optical",
        radiometric_bits=11,
        reference="DigitalGlobe (2016) WorldView-3 Datasheet",
        feasible_indices=["NDVI","EVI","GNDVI","NDRE","CIRe","SAVI","MSAVI","PRI"],
    )

    SENSOR_REGISTRY["Maxar_WV3_SWIR"] = SensorSpec(
        sensor_id="Maxar_WV3_SWIR",
        platform="Maxar WorldView-3",
        bands=[
            BandSpec("swir1", 1210.0, 85.0),
            BandSpec("swir2", 1570.0, 90.0),
            BandSpec("swir3", 1660.0, 90.0),
            BandSpec("swir4", 1730.0, 85.0),
            BandSpec("swir5", 2165.0, 95.0),
            BandSpec("swir6", 2205.0, 90.0),
            BandSpec("swir7", 2260.0, 85.0),
            BandSpec("swir8", 2330.0, 90.0),
        ],
        gsd_m=3.7,
        modality="optical",
        radiometric_bits=11,
    )

    # ---- OPTICAL: MEDIUM RESOLUTION --------------------------------------

    SENSOR_REGISTRY["Sentinel2_L2A"] = SensorSpec(
        sensor_id="Sentinel2_L2A",
        platform="ESA Sentinel-2A/2B",
        bands=[
            BandSpec("B01_coastal",  443.0,  27.0),
            BandSpec("B02_blue",     490.0,  98.0),
            BandSpec("B03_green",    560.0,  45.0),
            BandSpec("B04_red",      665.0,  38.0),
            BandSpec("B05_re1",      705.0,  19.0),
            BandSpec("B06_re2",      740.0,  18.0),
            BandSpec("B07_re3",      783.0,  28.0),
            BandSpec("B08_nir",      842.0, 145.0),
            BandSpec("B08A_nir_n",   865.0,  33.0),
            BandSpec("B09_wv",       945.0,  26.0),
            BandSpec("B11_swir1",   1610.0,  91.0),
            BandSpec("B12_swir2",   2190.0, 175.0),
        ],
        gsd_m=10.0,
        modality="optical",
        radiometric_bits=16,
        coverage="Global, 10m, free",
        reference="ESA (2023) Sentinel-2 Product Specification v14.9",
        feasible_indices=["NDVI","EVI","SAVI","MSAVI","GNDVI","NDRE","CIRe","IRECI",
                          "NBR","NDWI","S2REI","SWIR_ratio"],
    )

    SENSOR_REGISTRY["Landsat9_OLI"] = SensorSpec(
        sensor_id="Landsat9_OLI",
        platform="USGS Landsat-9",
        bands=[
            BandSpec("B1_coastal",  443.0,  16.0),
            BandSpec("B2_blue",     482.0,  60.0),
            BandSpec("B3_green",    562.0,  57.0),
            BandSpec("B4_red",      655.0,  37.0),
            BandSpec("B5_nir",      865.0,  28.0),
            BandSpec("B6_swir1",   1609.0,  85.0),
            BandSpec("B7_swir2",   2201.0, 187.0),
            BandSpec("B8_pan",      590.0, 172.0),
        ],
        gsd_m=30.0,
        modality="optical",
        radiometric_bits=16,
        coverage="Global, 30m, free",
        reference="USGS (2023) Landsat Collection 2 Product Guide",
        feasible_indices=["NDVI","EVI","SAVI","GNDVI","NBR","NDWI"],
    )

    SENSOR_REGISTRY["PlanetScope_PS2"] = SensorSpec(
        sensor_id="PlanetScope_PS2",
        platform="Planet Labs PlanetScope",
        bands=[
            BandSpec("blue",  490.0, 50.0),
            BandSpec("green", 565.0, 36.0),
            BandSpec("red",   665.0, 31.0),
            BandSpec("nir",   865.0, 90.0),
        ],
        gsd_m=3.0,
        modality="optical",
        radiometric_bits=12,
        feasible_indices=["NDVI","EVI2","SAVI","GNDVI","ExG","GLI"],
    )

    SENSOR_REGISTRY["Micasense_RedEdge"] = SensorSpec(
        sensor_id="Micasense_RedEdge",
        platform="Micasense RedEdge-MX (UAV)",
        bands=[
            BandSpec("blue",      475.0, 32.0),
            BandSpec("green",     560.0, 27.0),
            BandSpec("red",       668.0, 14.0),
            BandSpec("red_edge",  717.0, 12.0),
            BandSpec("nir",       840.0, 57.0),
        ],
        gsd_m=0.08,
        modality="optical",
        radiometric_bits=12,
        coverage="UAV, up to 0.03–0.10m",
        feasible_indices=["NDVI","NDRE","CIRe","EVI","SAVI","ExG"],
    )

    # ---- HYPERSPECTRAL ---------------------------------------------------

    SENSOR_REGISTRY["AVIRIS_NG"] = SensorSpec(
        sensor_id="AVIRIS_NG",
        platform="NASA AVIRIS-NG (airborne)",
        bands=[
            BandSpec(f"band_{i+1}", 380.0 + i * 5.0, 5.0)
            for i in range(425)
        ],
        gsd_m=1.0,
        modality="optical",
        radiometric_bits=12,
        coverage="Campaign-based, ~1m airborne",
        reference="Green R.O. et al. (1998) AVIRIS. RSE 65(3):227-248.",
        feasible_indices=["NDVI","EVI","PRI","CAI","LCI","NDWI","All_continuum_features"],
    )

    SENSOR_REGISTRY["EnMAP"] = SensorSpec(
        sensor_id="EnMAP",
        platform="DLR EnMAP satellite",
        bands=[
            BandSpec(f"VNIR_{i+1}", 420.0 + i * 6.5, 6.5)
            for i in range(88)
        ] + [
            BandSpec(f"SWIR_{i+1}", 900.0 + i * 10.0, 10.0)
            for i in range(155)
        ],
        gsd_m=30.0,
        modality="optical",
        radiometric_bits=14,
        coverage="Global, 30m",
        reference="Guanter L. et al. (2015) EnMAP overview. RSE 147:20-30.",
    )

    # ---- LIDAR -----------------------------------------------------------

    SENSOR_REGISTRY["NEON_AOP_LiDAR"] = SensorSpec(
        sensor_id="NEON_AOP_LiDAR",
        platform="NEON Airborne Observation Platform",
        bands=[
            BandSpec("chm",           None, None, 0.0, 60.0, "m",     "Canopy Height Model"),
            BandSpec("dsm",           None, None, 0.0, 700.0, "m",    "Digital Surface Model"),
            BandSpec("dtm",           None, None, 0.0, 700.0, "m",    "Digital Terrain Model"),
            BandSpec("intensity",     None, None, 0.0, 65535.0, "DN", "Return Intensity"),
            BandSpec("point_density", None, None, 0.0, 50.0, "pts/m2","Point Density"),
            BandSpec("height_p25",    None, None, 0.0, 60.0, "m",     "25th pct height"),
            BandSpec("height_p50",    None, None, 0.0, 60.0, "m",     "Median height"),
            BandSpec("height_p75",    None, None, 0.0, 60.0, "m",     "75th pct height"),
            BandSpec("height_p95",    None, None, 0.0, 60.0, "m",     "95th pct height (CHM proxy)"),
            BandSpec("height_cv",     None, None, 0.0, 2.0, "",       "CV of height returns"),
        ],
        gsd_m=1.0,
        modality="lidar",
        radiometric_bits=32,
        reference="NEON (2023) AOP LiDAR Point Cloud Data Product",
        feasible_indices=["height_mean","height_cv","canopy_cover","pai","lai_lidar"],
    )

    SENSOR_REGISTRY["UAV_LiDAR_generic"] = SensorSpec(
        sensor_id="UAV_LiDAR_generic",
        platform="Generic UAV LiDAR (e.g. Velodyne VLP-16)",
        bands=[
            BandSpec("chm",       None, None, 0.0, 40.0, "m"),
            BandSpec("dsm",       None, None, 0.0, 700.0, "m"),
            BandSpec("dtm",       None, None, 0.0, 700.0, "m"),
            BandSpec("intensity", None, None, 0.0, 255.0, "DN"),
        ],
        gsd_m=0.1,
        modality="lidar",
        radiometric_bits=16,
        feasible_indices=["height_mean","height_p95","canopy_cover"],
    )

    # ---- SAR -------------------------------------------------------------

    SENSOR_REGISTRY["Sentinel1_GRD_IW"] = SensorSpec(
        sensor_id="Sentinel1_GRD_IW",
        platform="ESA Sentinel-1A/1B",
        bands=[
            BandSpec("VV", None, None, -30.0, 5.0, "dB", "VV backscatter"),
            BandSpec("VH", None, None, -35.0, 0.0, "dB", "VH backscatter"),
        ],
        gsd_m=10.0,
        modality="sar",
        radiometric_bits=16,
        coverage="Global, 10m, free, 6-day revisit",
        reference="ESA (2023) Sentinel-1 Product Specification v3.9",
        feasible_indices=["SAR_VV_VH_ratio","SAR_RVI","SAR_backscatter_mean","SAR_cross_pol"],
    )

    SENSOR_REGISTRY["ALOS2_PALSAR2"] = SensorSpec(
        sensor_id="ALOS2_PALSAR2",
        platform="JAXA ALOS-2 PALSAR-2",
        bands=[
            BandSpec("HH", None, None, -30.0, 5.0, "dB", "HH backscatter L-band"),
            BandSpec("HV", None, None, -35.0, 0.0, "dB", "HV backscatter L-band"),
        ],
        gsd_m=25.0,
        modality="sar",
        radiometric_bits=16,
        coverage="Global, L-band (longer wavelength → better biomass sensitivity)",
        reference="Shimada M. et al. (2014) PALSAR-2. IGARSS.",
        feasible_indices=["SAR_HH_HV_ratio","SAR_RVI_L","SAR_backscatter_L"],
    )

    SENSOR_REGISTRY["UAVSAR_PolSAR"] = SensorSpec(
        sensor_id="UAVSAR_PolSAR",
        platform="NASA/JPL UAVSAR",
        bands=[
            BandSpec("HH",  None, None, -30.0, 5.0, "dB"),
            BandSpec("HV",  None, None, -35.0, 0.0, "dB"),
            BandSpec("VH",  None, None, -35.0, 0.0, "dB"),
            BandSpec("VV",  None, None, -30.0, 5.0, "dB"),
            BandSpec("PauliR",  None, None, 0.0, 1.0, ""),
            BandSpec("PauliG",  None, None, 0.0, 1.0, ""),
            BandSpec("PauliB",  None, None, 0.0, 1.0, ""),
        ],
        gsd_m=1.7,
        modality="sar",
        radiometric_bits=32,
        feasible_indices=["Pauli_decomp","Entropy_Anisotropy_Alpha","SAR_VV_VH_ratio"],
    )

    # ---- TOPOGRAPHIC -----------------------------------------------------

    SENSOR_REGISTRY["SRTM_30m"] = SensorSpec(
        sensor_id="SRTM_30m",
        platform="NASA/NGA SRTM (Feb 2000)",
        bands=[
            BandSpec("elevation_m",        None, None, -100.0, 8000.0, "m"),
            BandSpec("slope_deg",          None, None, 0.0, 90.0, "deg"),
            BandSpec("aspect_deg",         None, None, 0.0, 360.0, "deg"),
            BandSpec("profile_curvature",  None, None, -500.0, 500.0, "1/m"),
            BandSpec("plan_curvature",     None, None, -500.0, 500.0, "1/m"),
            BandSpec("roughness_m",        None, None, 0.0, 100.0, "m"),
            BandSpec("twi",               None, None, -5.0, 20.0, ""),
            BandSpec("hillshade",         None, None, 0.0, 1.0, ""),
        ],
        gsd_m=30.0,
        modality="topographic",
        radiometric_bits=16,
        coverage="Global 60N-56S, free (ESA STEP CDN, no auth)",
        reference="Farr T.G. et al. (2007) SRTM mission. Rev. Geophys. 45.",
    )

    SENSOR_REGISTRY["ALOS_AW3D30"] = SensorSpec(
        sensor_id="ALOS_AW3D30",
        platform="JAXA ALOS World 3D-30",
        bands=[BandSpec("elevation_m", None, None, -100.0, 9000.0, "m")],
        gsd_m=30.0,
        modality="topographic",
        radiometric_bits=16,
        coverage="Global, free, slightly better than SRTM in many regions",
        reference="Takaku J. et al. (2014) ALOS-AW3D. IGARSS.",
    )

    # ---- CLIMATE ---------------------------------------------------------

    SENSOR_REGISTRY["CHIRPS_rainfall"] = SensorSpec(
        sensor_id="CHIRPS_rainfall",
        platform="UCSB Climate Hazards Group CHIRPS",
        bands=[BandSpec("rainfall_mm", None, None, 0.0, 600.0, "mm/month")],
        gsd_m=5000.0,
        modality="climate",
        radiometric_bits=16,
        coverage="50S-50N, 1981-present, free",
        reference="Funk C. et al. (2015) CHIRPS. Sci. Data 2:150066.",
    )

    SENSOR_REGISTRY["ERA5_climate"] = SensorSpec(
        sensor_id="ERA5_climate",
        platform="ECMWF ERA5 Reanalysis",
        bands=[
            BandSpec("temperature_2m",    None, None, 200.0, 340.0, "K"),
            BandSpec("precipitation",     None, None, 0.0, 0.05, "m/hr"),
            BandSpec("relative_humidity", None, None, 0.0, 100.0, "%"),
            BandSpec("solar_radiation",   None, None, 0.0, 1400.0, "W/m2"),
            BandSpec("wind_speed",        None, None, 0.0, 50.0, "m/s"),
        ],
        gsd_m=27800.0,
        modality="climate",
        radiometric_bits=16,
        coverage="Global, hourly, 0.25deg, 1940-present, free",
        reference="Hersbach H. et al. (2020) ERA5. Q.J.R.Meteorol.Soc. 146:1999.",
    )

    SENSOR_REGISTRY["MODIS_LST"] = SensorSpec(
        sensor_id="MODIS_LST",
        platform="NASA MODIS Terra/Aqua",
        bands=[
            BandSpec("LST_day",   None, None, 200.0, 340.0, "K"),
            BandSpec("LST_night", None, None, 200.0, 340.0, "K"),
        ],
        gsd_m=1000.0,
        modality="climate",
        radiometric_bits=12,
        coverage="Global, daily, free",
        reference="Wan Z. (2008) MOD11 user guide. UCSB.",
    )


# Initialize registry on import
_register()


def list_sensors(modality: Optional[str] = None) -> List[str]:
    """List all registered sensor IDs, optionally filtered by modality."""
    if modality:
        return [sid for sid, spec in SENSOR_REGISTRY.items() if spec.modality == modality]
    return list(SENSOR_REGISTRY.keys())


def get_sensor(sensor_id: str) -> SensorSpec:
    """Get sensor specification by ID."""
    if sensor_id not in SENSOR_REGISTRY:
        raise KeyError(f"Sensor '{sensor_id}' not in registry. Available: {list_sensors()}")
    return SENSOR_REGISTRY[sensor_id]


def auto_detect_sensor(n_bands: int, band_names: Optional[List[str]] = None) -> Optional[str]:
    """
    Auto-detect sensor from band count and optional band names.
    Returns best-matching sensor_id or None.
    """
    if band_names:
        bn_lower = [b.lower() for b in band_names]
        best_match = None
        best_score = 0
        for sid, spec in SENSOR_REGISTRY.items():
            score = sum(b.lower() in bn_lower for b in spec.band_names)
            if score > best_score:
                best_score = score
                best_match = sid
        if best_score >= max(1, n_bands // 2):
            return best_match

    # Fallback: match by band count
    exact = [sid for sid, spec in SENSOR_REGISTRY.items() if spec.n_bands == n_bands]
    if len(exact) == 1:
        return exact[0]
    return None


def register_custom_sensor(spec: SensorSpec) -> None:
    """Register a custom sensor specification."""
    SENSOR_REGISTRY[spec.sensor_id] = spec
