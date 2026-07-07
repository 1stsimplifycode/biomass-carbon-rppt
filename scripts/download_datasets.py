"""
Dataset download script for public open datasets.

Datasets:
    1. ReforesTree  — Zenodo DOI: 10.5281/zenodo.6813783
    2. NEON AOP     — NEON Data API
    3. GEDI L4A     — NASA EarthData (requires credentials)
    4. TreeSatAI    — Zenodo (European tree species)

Usage:
    python scripts/download_datasets.py --dataset refostree
    python scripts/download_datasets.py --dataset all
"""
import argparse
import os
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

DATA_ROOT = Path("data/raw")

DATASETS = {
    "refores_tree": {
        "description": "ReforesTree: 750 RGB drone images with biomass labels (5 species)",
        "zenodo_url": "https://zenodo.org/record/6813783/files/refores_tree_dataset.zip",
        "target_dir": DATA_ROOT / "refores_tree",
        "license": "CC BY 4.0",
        "reference": "Reiersen et al. 2022",
    },
    "treesatai": {
        "description": "TreeSatAI: 50cm aerial images, 15 European tree species, 200k+ patches",
        "zenodo_url": "https://zenodo.org/record/6780578/files/TreeSatAI-Time-Series.zip",
        "target_dir": DATA_ROOT / "treesatai",
        "license": "CC BY 4.0",
        "reference": "Ahlswede et al. 2023",
    },
}


def download_file(url: str, dest: Path, chunk_size: int = 8192) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {url}\n  → {dest}")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req) as response, open(dest, "wb") as out_file:
        total = int(response.headers.get("Content-Length", 0))
        downloaded = 0
        while True:
            chunk = response.read(chunk_size)
            if not chunk:
                break
            out_file.write(chunk)
            downloaded += len(chunk)
            if total:
                pct = 100 * downloaded / total
                print(f"\r  {pct:.1f}% ({downloaded // 1024 // 1024} MB / {total // 1024 // 1024} MB)", end="")
    print()


def extract_zip(zip_path: Path, target_dir: Path) -> None:
    import zipfile
    target_dir.mkdir(parents=True, exist_ok=True)
    print(f"Extracting {zip_path} → {target_dir}")
    with zipfile.ZipFile(zip_path, "r") as z:
        z.extractall(target_dir)
    zip_path.unlink()
    print("Extraction complete.")


def download_refores_tree() -> None:
    info = DATASETS["refores_tree"]
    target = info["target_dir"]
    if target.exists() and any(target.iterdir()):
        print(f"ReforesTree already present at {target}, skipping.")
        return

    zip_path = DATA_ROOT / "refores_tree.zip"
    try:
        download_file(info["zenodo_url"], zip_path)
        extract_zip(zip_path, target)
        print(f"[OK] ReforesTree dataset ready at {target}")
    except Exception as e:
        print(f"[FAIL] Failed to download ReforesTree: {e}")
        print("  Manual download: https://zenodo.org/record/6813783")


def download_treesatai() -> None:
    info = DATASETS["treesatai"]
    target = info["target_dir"]
    if target.exists() and any(target.iterdir()):
        print(f"TreeSatAI already present at {target}, skipping.")
        return

    zip_path = DATA_ROOT / "treesatai.zip"
    try:
        download_file(info["zenodo_url"], zip_path)
        extract_zip(zip_path, target)
        print(f"[OK] TreeSatAI dataset ready at {target}")
    except Exception as e:
        print(f"[FAIL] Failed to download TreeSatAI: {e}")
        print("  Manual download: https://zenodo.org/record/6780578")


def instructions_gedi() -> None:
    print("""
GEDI L4A (Global Biomass):
  1. Create an account at: https://urs.earthdata.nasa.gov/
  2. Download GEDI L4A data using NASA EarthData API or AppEEARS:
     https://appeears.earthdatacloud.nasa.gov/
  3. Place GeoTIFF files in: data/raw/gedi_l4a/

  Or use the GEDI Python API:
    pip install gedi
    python -c "import gedi; gedi.download(...)"
""")


def instructions_neon() -> None:
    print("""
NEON AOP (1m Airborne Imagery + Tree Inventory):
  1. Visit: https://data.neonscience.org/data-products/DP1.30010.001
  2. Use the NEON API:
     pip install neonUtilities  # R package via rpy2, or use the Python API
  3. Or download directly:
     https://www.neonscience.org/data-collection/airborne-remote-sensing
  4. Target sites: OSBS (Florida scrub), TALL (Alabama longleaf pine), TREE (Wisconsin)
  5. Place imagery in: data/raw/neon_aop/
""")


def generate_synthetic_note() -> None:
    print("""
If you don't have real data yet, generate synthetic data for testing:
    python scripts/generate_synthetic_data.py --n_images 50 --image_size 512
""")


def main():
    parser = argparse.ArgumentParser(description="Download public biomass/forestry datasets")
    parser.add_argument(
        "--dataset",
        choices=["refores_tree", "treesatai", "gedi", "neon", "all", "info"],
        default="info",
        help="Which dataset to download",
    )
    args = parser.parse_args()

    DATA_ROOT.mkdir(parents=True, exist_ok=True)
    print(f"Data directory: {DATA_ROOT.absolute()}")
    print()

    if args.dataset in ("refores_tree", "all"):
        download_refores_tree()
    if args.dataset in ("treesatai", "all"):
        download_treesatai()
    if args.dataset in ("gedi", "all", "info"):
        instructions_gedi()
    if args.dataset in ("neon", "all", "info"):
        instructions_neon()
    if args.dataset in ("all", "info"):
        generate_synthetic_note()

    print("\nDone. See data/raw/ for downloaded datasets.")


if __name__ == "__main__":
    main()

