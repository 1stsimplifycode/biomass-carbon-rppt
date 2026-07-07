"""
Acquire real satellite / map imagery for GKVK Bengaluru campus.

Sources (in priority order):
  1. ESRI World Imagery via XYZ tiles — sub-meter RGB, no auth required
  2. Sentinel-2 L2A via Copernicus Data Space — 10 m multispectral (BGRN), free account needed
  3. Bhuvan WMS (ISRO) — 0.5 m Indian data, requires Bhuvan registration

Usage:
  python scripts/acquire_gkvk_data.py --source esri --area demo
  python scripts/acquire_gkvk_data.py --source sentinel2 --area full --s2_user EMAIL --s2_pass PASS
  python scripts/acquire_gkvk_data.py --source esri --area full --zoom 19
"""

import argparse
import io
import math
import os
import sys
import time
from pathlib import Path
from typing import List, Tuple

import numpy as np
import requests
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.utils.logging_utils import get_logger
from src.utils.io_utils import ensure_dir, save_json

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Coordinate helpers (pure Python, no mercantile dependency for tile maths)
# ---------------------------------------------------------------------------

def _deg2num(lat_deg: float, lon_deg: float, zoom: int) -> Tuple[int, int]:
    lat_r = math.radians(lat_deg)
    n = 2 ** zoom
    x = int((lon_deg + 180.0) / 360.0 * n)
    y = int((1.0 - math.log(math.tan(lat_r) + 1.0 / math.cos(lat_r)) / math.pi) / 2.0 * n)
    return x, y


def _num2deg(x: int, y: int, zoom: int) -> Tuple[float, float]:
    """Return (lat_north, lon_west) for tile upper-left corner."""
    n = 2 ** zoom
    lon = x / n * 360.0 - 180.0
    lat_r = math.atan(math.sinh(math.pi * (1 - 2 * y / n)))
    lat = math.degrees(lat_r)
    return lat, lon


def _tile_bbox(x: int, y: int, zoom: int):
    """(west, south, east, north) in WGS84 for the tile."""
    lat_n, lon_w = _num2deg(x, y, zoom)
    lat_s, lon_e = _num2deg(x + 1, y + 1, zoom)
    return lon_w, lat_s, lon_e, lat_n


def _tiles_for_bbox(west, south, east, north, zoom: int) -> List[Tuple[int, int]]:
    x0, y0 = _deg2num(north, west, zoom)
    x1, y1 = _deg2num(south, east, zoom)
    tiles = []
    for x in range(min(x0, x1), max(x0, x1) + 1):
        for y in range(min(y0, y1), max(y0, y1) + 1):
            tiles.append((x, y))
    return tiles


def _tile_gsd_m(lat_deg: float, zoom: int) -> float:
    """Ground sample distance in metres per pixel for a 256-px tile."""
    C = 2 * math.pi * 6378137  # Earth circumference
    return C * math.cos(math.radians(lat_deg)) / (2 ** zoom * 256)

# ---------------------------------------------------------------------------
# ESRI World Imagery downloader
# ---------------------------------------------------------------------------

ESRI_URL = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
HEADERS = {"User-Agent": "biomass-carbon-research/1.0 (academic research)"}


def _download_tile(x: int, y: int, zoom: int, out_path: Path, retries: int = 3) -> bool:
    url = ESRI_URL.format(z=zoom, x=x, y=y)
    for attempt in range(retries):
        try:
            r = requests.get(url, headers=HEADERS, timeout=30)
            if r.status_code == 200:
                out_path.write_bytes(r.content)
                return True
            elif r.status_code == 429:
                time.sleep(2 ** attempt)
            else:
                logger.warning(f"HTTP {r.status_code} for tile {x}/{y}/{zoom}")
                return False
        except requests.RequestException as e:
            if attempt < retries - 1:
                time.sleep(1 + attempt)
            else:
                logger.error(f"Download failed {x}/{y}/{zoom}: {e}")
                return False
    return False


def download_esri_tiles(
    west: float, south: float, east: float, north: float,
    zoom: int,
    out_dir: Path,
    rate_limit: float = 0.05,
) -> List[Path]:
    """Download ESRI World Imagery tiles and return sorted list of downloaded PNG paths."""
    ensure_dir(out_dir)
    tiles = _tiles_for_bbox(west, south, east, north, zoom)
    gsd = _tile_gsd_m((north + south) / 2, zoom)
    logger.info(f"Downloading {len(tiles)} tiles at zoom={zoom} (~{gsd:.2f} m/px)")

    paths = []
    for i, (x, y) in enumerate(tiles, 1):
        out = out_dir / f"tile_{zoom}_{x}_{y}.png"
        if out.exists():
            paths.append(out)
            continue
        ok = _download_tile(x, y, zoom, out)
        if ok:
            paths.append(out)
            if i % 20 == 0:
                logger.info(f"  {i}/{len(tiles)} tiles downloaded")
        time.sleep(rate_limit)

    logger.info(f"Downloaded {len(paths)}/{len(tiles)} tiles")
    return sorted(paths)


# ---------------------------------------------------------------------------
# Mosaic tiles → GeoTIFF
# ---------------------------------------------------------------------------

def _png_to_array(path: Path):
    import rasterio
    with rasterio.open(path) as src:
        return src.read(), src.profile


def mosaic_tiles_to_geotiff(
    tile_paths: List[Path],
    zoom: int,
    out_path: Path,
    target_epsg: int = 32643,
    pixel_size_m: float = 0.5,
) -> Path:
    """Mosaic downloaded PNG tiles into a projected, georeferenced GeoTIFF."""
    try:
        import rasterio
        from rasterio.transform import from_bounds
        from rasterio.crs import CRS
        from rasterio.warp import reproject, Resampling, calculate_default_transform
        from PIL import Image
    except ImportError as e:
        logger.error(f"Missing dependency: {e}. Run: pip install rasterio pillow")
        sys.exit(1)

    ensure_dir(out_path.parent)

    # Parse (x, y, zoom) from filename
    parsed = []
    for p in tile_paths:
        parts = p.stem.split("_")  # tile_z_x_y
        if len(parts) == 4:
            z, x, y = int(parts[1]), int(parts[2]), int(parts[3])
            parsed.append((x, y, p))

    if not parsed:
        raise ValueError("No valid tiles found")

    xs = [t[0] for t in parsed]
    ys = [t[1] for t in parsed]
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(ys), max(ys)
    cols = x1 - x0 + 1
    rows = y1 - y0 + 1
    W, H = cols * 256, rows * 256

    canvas = np.zeros((3, H, W), dtype=np.uint8)
    for x, y, path in parsed:
        try:
            img = np.array(Image.open(path).convert("RGB"))  # (256,256,3)
            px = (x - x0) * 256
            py = (y - y0) * 256
            canvas[:, py:py+256, px:px+256] = img.transpose(2, 0, 1)
        except Exception as e:
            logger.warning(f"Could not open {path}: {e}")

    # Compute WGS84 bounding box of mosaic
    lat_n, lon_w = _num2deg(x0, y0, zoom)
    lat_s, lon_e = _num2deg(x1 + 1, y1 + 1, zoom)

    # Write temp WGS84 GeoTIFF
    wgs84_tmp = out_path.with_suffix(".wgs84.tif")
    from rasterio.transform import from_bounds as _fb
    transform_wgs = _fb(lon_w, lat_s, lon_e, lat_n, W, H)
    with rasterio.open(
        wgs84_tmp, "w",
        driver="GTiff", height=H, width=W, count=3,
        dtype="uint8", crs=CRS.from_epsg(4326),
        transform=transform_wgs, compress="deflate",
    ) as dst:
        dst.write(canvas)

    # Reproject to UTM
    dst_crs = CRS.from_epsg(target_epsg)
    with rasterio.open(wgs84_tmp) as src:
        t, w, h = calculate_default_transform(
            src.crs, dst_crs, src.width, src.height, *src.bounds,
            resolution=(pixel_size_m, pixel_size_m),
        )
        profile = src.profile.copy()
        profile.update(crs=dst_crs, transform=t, width=w, height=h, compress="deflate")
        with rasterio.open(out_path, "w", **profile) as dst:
            for band in range(1, 4):
                reproject(
                    source=rasterio.band(src, band),
                    destination=rasterio.band(dst, band),
                    src_transform=src.transform,
                    src_crs=src.crs,
                    dst_transform=t,
                    dst_crs=dst_crs,
                    resampling=Resampling.bilinear,
                )

    wgs84_tmp.unlink()
    logger.info(f"Mosaic saved: {out_path} ({w}x{h} px, {pixel_size_m}m/px, EPSG:{target_epsg})")
    return out_path


# ---------------------------------------------------------------------------
# Sentinel-2 downloader (Copernicus Data Space — free account required)
# ---------------------------------------------------------------------------

def _copernicus_oauth_token(username: str, password: str) -> str:
    url = "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token"
    r = requests.post(url, data={
        "client_id": "cdse-public",
        "grant_type": "password",
        "username": username,
        "password": password,
    })
    r.raise_for_status()
    return r.json()["access_token"]


def download_sentinel2(
    west: float, south: float, east: float, north: float,
    start_date: str, end_date: str,
    cloud_pct: int,
    out_dir: Path,
    username: str,
    password: str,
    bands: List[str] = None,
) -> List[Path]:
    """
    Download Sentinel-2 L2A scenes from Copernicus Data Space (free account needed).
    Returns list of downloaded .SAFE paths.
    """
    if bands is None:
        bands = ["B02", "B03", "B04", "B08"]  # B, G, R, NIR at 10m

    try:
        import sentinelsat
    except ImportError:
        logger.error("sentinelsat not installed. Run: pip install sentinelsat")
        return []

    from sentinelsat import SentinelAPI
    ensure_dir(out_dir)

    api = SentinelAPI(
        username, password,
        "https://apihub.copernicus.eu/apihub",
    )

    footprint = f"POLYGON(({west} {south},{east} {south},{east} {north},{west} {north},{west} {south}))"
    products = api.query(
        area=footprint,
        date=(start_date.replace("-", ""), end_date.replace("-", "")),
        platformname="Sentinel-2",
        producttype="S2MSI2A",
        cloudcoverpercentage=(0, cloud_pct),
    )

    if not products:
        logger.warning("No Sentinel-2 scenes found for the given parameters.")
        return []

    logger.info(f"Found {len(products)} Sentinel-2 scenes; downloading best 2...")
    # Pick lowest cloud cover
    df = api.to_dataframe(products).sort_values("cloudcoverpercentage").head(2)
    paths = []
    for product_id in df.index:
        info = api.get_product_odata(product_id)
        name = info["title"]
        out = out_dir / (name + ".SAFE")
        if out.exists():
            logger.info(f"  Already exists: {name}")
            paths.append(out)
            continue
        logger.info(f"  Downloading {name}")
        api.download(product_id, directory_path=out_dir)
        paths.append(out)

    return paths


def sentinel2_to_geotiff(safe_dir: Path, out_path: Path, target_epsg: int = 32643) -> Path:
    """Extract B02,B03,B04,B08 from a .SAFE folder and write a 4-band 10m GeoTIFF."""
    import rasterio
    from rasterio.warp import reproject, Resampling, calculate_default_transform
    from rasterio.crs import CRS

    jp2_files = list(safe_dir.rglob("*_10m.jp2"))
    wanted_suffix = ["_B02_10m.jp2", "_B03_10m.jp2", "_B04_10m.jp2", "_B08_10m.jp2"]
    band_paths = {}
    for w in wanted_suffix:
        matches = [f for f in jp2_files if f.name.endswith(w)]
        if matches:
            band_paths[w.split("_")[1]] = matches[0]

    if not band_paths:
        logger.error("Could not find 10m band files in SAFE directory")
        return None

    bands_ordered = ["B02", "B03", "B04", "B08"]
    arrays = []
    profile = None
    for b in bands_ordered:
        if b not in band_paths:
            logger.warning(f"Band {b} not found; filling with zeros")
            arrays.append(None)
            continue
        with rasterio.open(band_paths[b]) as src:
            arrays.append(src.read(1).astype(np.uint16))
            if profile is None:
                profile = src.profile
                src_bounds = src.bounds
                src_crs = src.crs

    if profile is None:
        return None

    H, W = arrays[0].shape if arrays[0] is not None else (0, 0)
    ensure_dir(out_path.parent)

    dst_crs = CRS.from_epsg(target_epsg)
    with rasterio.open(band_paths[bands_ordered[0]]) as src:
        t, w, h = calculate_default_transform(
            src.crs, dst_crs, W, H, *src_bounds)
        out_profile = profile.copy()
        out_profile.update(
            crs=dst_crs, transform=t, width=w, height=h,
            count=4, dtype="uint16", compress="deflate",
        )

    with rasterio.open(out_path, "w", **out_profile) as dst:
        for i, arr in enumerate(arrays):
            if arr is None:
                dst.write(np.zeros((h, w), dtype=np.uint16), i + 1)
            else:
                with rasterio.open(band_paths[bands_ordered[i]]) as src:
                    reproject(
                        source=rasterio.band(src, 1),
                        destination=rasterio.band(dst, i + 1),
                        src_transform=src.transform, src_crs=src.crs,
                        dst_transform=t, dst_crs=dst_crs,
                        resampling=Resampling.bilinear,
                    )

    logger.info(f"Sentinel-2 GeoTIFF: {out_path} (4 bands, 10m)")
    return out_path


# ---------------------------------------------------------------------------
# Bhuvan WMS (ISRO) downloader
# ---------------------------------------------------------------------------

def download_bhuvan_wms(
    west: float, south: float, east: float, north: float,
    out_path: Path,
    width: int = 4096,
    height: int = 4096,
    api_key: str = "",
) -> Path:
    """
    Download high-resolution Cartosat/ResourceSat imagery via Bhuvan WMS.
    Requires free Bhuvan account: https://bhuvan.nrsc.gov.in
    Set BHUVAN_API_KEY env var or pass api_key parameter.
    """
    import rasterio
    from rasterio.transform import from_bounds
    from rasterio.crs import CRS
    from PIL import Image

    key = api_key or os.environ.get("BHUVAN_API_KEY", "")
    # Bhuvan NRSC WMS endpoint (public layer without token)
    base = "https://bhuvan-vec2.nrsc.gov.in/bhuvan/wms"
    params = {
        "SERVICE": "WMS",
        "VERSION": "1.1.1",
        "REQUEST": "GetMap",
        "LAYERS": "india_spot_merged",
        "STYLES": "",
        "CRS": "EPSG:4326",
        "BBOX": f"{west},{south},{east},{north}",
        "WIDTH": width,
        "HEIGHT": height,
        "FORMAT": "image/png",
    }
    if key:
        params["API_KEY"] = key

    logger.info(f"Fetching Bhuvan WMS: {width}x{height} px")
    try:
        r = requests.get(base, params=params, headers=HEADERS, timeout=120)
        if "xml" in r.headers.get("Content-Type", "").lower():
            logger.error(f"Bhuvan WMS error: {r.text[:300]}")
            return None
        r.raise_for_status()
        img = np.array(Image.open(io.BytesIO(r.content)).convert("RGB"))
    except Exception as e:
        logger.error(f"Bhuvan WMS download failed: {e}")
        return None

    ensure_dir(out_path.parent)
    transform = from_bounds(west, south, east, north, width, height)
    with rasterio.open(
        out_path, "w",
        driver="GTiff", height=height, width=width, count=3,
        dtype="uint8", crs=CRS.from_epsg(4326),
        transform=transform, compress="deflate",
    ) as dst:
        dst.write(img.transpose(2, 0, 1))

    logger.info(f"Bhuvan WMS saved: {out_path}")
    return out_path


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description="Acquire GKVK Bengaluru imagery")
    ap.add_argument("--source", choices=["esri", "sentinel2", "bhuvan"], default="esri",
                    help="Imagery source")
    ap.add_argument("--area", choices=["demo", "full"], default="demo",
                    help="demo=1km² quick test | full=full campus")
    ap.add_argument("--zoom", type=int, default=19,
                    help="Zoom level for ESRI tiles (18=0.60m, 19=0.30m, 20=0.15m)")
    ap.add_argument("--s2_user", default="", help="Copernicus Data Space username")
    ap.add_argument("--s2_pass", default="", help="Copernicus Data Space password")
    ap.add_argument("--bhuvan_key", default="", help="Bhuvan API key (optional)")
    ap.add_argument("--config", default="configs/gkvk_config.yaml")
    args = ap.parse_args()

    with open(ROOT / args.config) as f:
        cfg = yaml.safe_load(f)

    bbox_key = "bbox_demo" if args.area == "demo" else "bbox"
    bb = cfg["site"][bbox_key]
    west, south, east, north = bb["west"], bb["south"], bb["east"], bb["north"]
    epsg   = cfg["site"]["epsg"]
    gsd    = cfg["site"]["pixel_size_m"]
    outdir = ROOT / cfg["output"]["imagery_dir"]
    ensure_dir(outdir)

    logger.info(f"Area: {args.area}  BBox: W={west} S={south} E={east} N={north}")
    logger.info(f"Source: {args.source}")

    meta = {"source": args.source, "area": args.area, "bbox": dict(west=west, south=south, east=east, north=north)}

    if args.source == "esri":
        tile_dir = outdir / "esri_tiles"
        paths = download_esri_tiles(west, south, east, north, args.zoom, tile_dir)
        if not paths:
            logger.error("No tiles downloaded. Check internet connection.")
            sys.exit(1)
        out_tif = outdir / f"gkvk_{args.area}_esri_z{args.zoom}.tif"
        mosaic_tiles_to_geotiff(paths, args.zoom, out_tif, target_epsg=epsg, pixel_size_m=gsd)
        meta.update({"geotiff": str(out_tif), "zoom": args.zoom, "bands": ["R", "G", "B"],
                     "gsd_m": gsd, "epsg": epsg})

    elif args.source == "sentinel2":
        if not args.s2_user or not args.s2_pass:
            logger.error("--s2_user and --s2_pass required for Sentinel-2 download.")
            logger.info("Register free at: https://dataspace.copernicus.eu")
            sys.exit(1)
        s2_dir = outdir / "sentinel2_safe"
        safe_paths = download_sentinel2(
            west, south, east, north,
            cfg["imagery"]["sentinel2_date_range"]["start"],
            cfg["imagery"]["sentinel2_date_range"]["end"],
            cfg["imagery"]["sentinel2_max_cloud_pct"],
            s2_dir, args.s2_user, args.s2_pass,
        )
        geotiffs = []
        for sp in safe_paths:
            out = outdir / f"{sp.stem}_BGRN.tif"
            r = sentinel2_to_geotiff(sp, out, target_epsg=epsg)
            if r:
                geotiffs.append(str(r))
        meta.update({"geotiffs": geotiffs, "bands": ["B", "G", "R", "NIR"], "gsd_m": 10.0, "epsg": epsg})

    elif args.source == "bhuvan":
        out_tif = outdir / f"gkvk_{args.area}_bhuvan.tif"
        r = download_bhuvan_wms(west, south, east, north, out_tif, api_key=args.bhuvan_key)
        if r:
            meta["geotiff"] = str(out_tif)
            meta.update({"bands": ["R", "G", "B"], "gsd_m": 0.5, "epsg": 4326})

    save_json(meta, outdir / "acquisition_meta.json")
    logger.info(f"Metadata: {outdir}/acquisition_meta.json")
    logger.info("Acquisition complete. Next: python scripts/prepare_gkvk_data.py")


if __name__ == "__main__":
    main()
