"""
Annotation utilities: converting between formats (COCO, YOLO, GeoJSON, polygon).
"""
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

try:
    import geopandas as gpd
    from shapely.geometry import Polygon, mapping
    GEOPANDAS_AVAILABLE = True
except ImportError:
    GEOPANDAS_AVAILABLE = False

from src.utils.logging_utils import get_logger

logger = get_logger(__name__)

SPECIES_LABELS = {"palm": 0, "mango": 1, "other": 2}
SPECIES_NAMES = {v: k for k, v in SPECIES_LABELS.items()}


def polygon_to_yolo_bbox(
    polygon: List[Tuple[float, float]],
    img_w: int,
    img_h: int,
) -> Tuple[float, float, float, float]:
    """
    Convert polygon vertices to YOLO format (cx, cy, w, h) normalized.
    All values in [0, 1].
    """
    xs = [p[0] for p in polygon]
    ys = [p[1] for p in polygon]
    x1, x2 = min(xs), max(xs)
    y1, y2 = min(ys), max(ys)
    cx = (x1 + x2) / 2.0 / img_w
    cy = (y1 + y2) / 2.0 / img_h
    w = (x2 - x1) / img_w
    h = (y2 - y1) / img_h
    return cx, cy, w, h


def coco_to_yolo(coco_path: str, output_dir: str) -> None:
    """Convert COCO JSON annotations to YOLO txt format per image."""
    with open(coco_path) as f:
        coco = json.load(f)

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    img_info = {img["id"]: img for img in coco["images"]}

    ann_by_img: Dict[int, List[Any]] = {}
    for ann in coco["annotations"]:
        ann_by_img.setdefault(ann["image_id"], []).append(ann)

    for img_id, anns in ann_by_img.items():
        info = img_info[img_id]
        W, H = info["width"], info["height"]
        fname = Path(info["file_name"]).stem
        lines = []
        for ann in anns:
            cat_id = ann["category_id"] - 1  # 0-indexed
            x, y, w, h = ann["bbox"]  # COCO: x,y,w,h (top-left corner)
            cx = (x + w / 2) / W
            cy = (y + h / 2) / H
            nw = w / W
            nh = h / H
            lines.append(f"{cat_id} {cx:.6f} {cy:.6f} {nw:.6f} {nh:.6f}")
        (out / f"{fname}.txt").write_text("\n".join(lines))

    logger.info(f"Converted {len(ann_by_img)} images to YOLO format in {output_dir}")


def geojson_to_coco(
    geojson_path: str,
    image_dir: str,
    output_path: str,
    category_field: str = "species",
) -> Dict:
    """Convert GeoJSON crown annotations to COCO JSON format."""
    if not GEOPANDAS_AVAILABLE:
        raise ImportError("geopandas is required for GeoJSON conversion")

    gdf = gpd.read_file(geojson_path)
    categories = [
        {"id": 1, "name": "palm"},
        {"id": 2, "name": "mango"},
        {"id": 3, "name": "other"},
    ]
    cat_map = {c["name"]: c["id"] for c in categories}

    images = []
    annotations = []
    ann_id = 1

    for img_path in sorted(Path(image_dir).glob("*.tif")):
        import cv2
        img = cv2.imread(str(img_path))
        if img is None:
            continue
        H, W = img.shape[:2]
        img_id = len(images) + 1
        images.append({"id": img_id, "file_name": img_path.name, "width": W, "height": H})

        img_geoms = gdf[gdf.get("image", "") == img_path.name] if "image" in gdf.columns else gdf
        for _, row in img_geoms.iterrows():
            geom = row.geometry
            if geom is None:
                continue
            bounds = geom.bounds  # minx, miny, maxx, maxy
            x, y = bounds[0], bounds[1]
            w = bounds[2] - bounds[0]
            h = bounds[3] - bounds[1]
            species = str(row.get(category_field, "other")).lower()
            cat_id = cat_map.get(species, 3)
            annotations.append(
                {
                    "id": ann_id,
                    "image_id": img_id,
                    "category_id": cat_id,
                    "bbox": [x, y, w, h],
                    "area": w * h,
                    "iscrowd": 0,
                }
            )
            ann_id += 1

    coco = {"images": images, "annotations": annotations, "categories": categories}
    with open(output_path, "w") as f:
        json.dump(coco, f, indent=2)
    logger.info(f"Written COCO JSON with {len(images)} images, {len(annotations)} annotations")
    return coco


def extract_crown_patches(
    image: np.ndarray,
    bboxes: List[Tuple[int, int, int, int]],
    patch_size: int = 128,
    padding: int = 8,
) -> List[np.ndarray]:
    """
    Extract square image patches centered on each bounding box.
    Args:
        image: (H, W, C) array
        bboxes: list of (x1, y1, x2, y2) in pixel coords
        patch_size: output patch side length
    Returns:
        list of (patch_size, patch_size, C) arrays
    """
    H, W = image.shape[:2]
    patches = []
    for x1, y1, x2, y2 in bboxes:
        cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
        half = patch_size // 2 + padding
        r1 = max(0, cy - half)
        r2 = min(H, cy + half)
        c1 = max(0, cx - half)
        c2 = min(W, cx + half)
        patch = image[r1:r2, c1:c2]
        import cv2
        patch = cv2.resize(patch, (patch_size, patch_size))
        patches.append(patch)
    return patches
