"""
Generates synthetic satellite imagery and annotations for pipeline testing.
No real data required — useful for validating the training pipeline.

Generates:
    - RGB tiles (simulated forest canopy)
    - Vegetation masks (binary)
    - Crown bounding boxes + YOLO labels
    - Species-labeled crown patches
    - Biomass tabular data with crown features
"""
import argparse
import json
import random
from pathlib import Path
from typing import List, Tuple

import cv2
import numpy as np

np.random.seed(42)
random.seed(42)


def make_crown_image(
    H: int = 512,
    W: int = 512,
    n_trees: int = 15,
    species: List[str] = None,
) -> Tuple[np.ndarray, np.ndarray, List[dict]]:
    """
    Generate a synthetic canopy RGB image with elliptical tree crowns.
    Returns:
        image: (H, W, 3) uint8 RGB
        mask:  (H, W) uint8 binary vegetation mask
        trees: list of {bbox, species, agb_kg, area_m2, ...}
    """
    if species is None:
        species = ["palm", "mango", "other"]

    # Base background: bare earth / grass (brownish)
    bg_color = np.array([120, 100, 70], dtype=np.uint8)
    image = np.ones((H, W, 3), dtype=np.uint8) * bg_color
    image += np.random.randint(-20, 20, image.shape, dtype=np.int8).astype(np.uint8)
    mask = np.zeros((H, W), dtype=np.uint8)

    trees = []
    for _ in range(n_trees):
        sp = random.choice(species)
        # Crown size varies by species
        if sp == "palm":
            rx = random.randint(15, 30)
            ry = random.randint(15, 30)
            crown_color = np.array([40, 110, 40])  # dark green
        elif sp == "mango":
            rx = random.randint(25, 55)
            ry = random.randint(20, 45)
            crown_color = np.array([50, 130, 50])  # medium green
        else:
            rx = random.randint(20, 45)
            ry = random.randint(20, 40)
            crown_color = np.array([60, 120, 60])

        # Clamp crown to fit inside the image with a minimum 1-pixel margin
        max_rx = max(1, (W - 2) // 2 - 1)
        max_ry = max(1, (H - 2) // 2 - 1)
        rx = min(rx, max_rx)
        ry = min(ry, max_ry)
        cx_lo, cx_hi = rx + 1, W - rx - 1
        cy_lo, cy_hi = ry + 1, H - ry - 1
        if cx_lo >= cx_hi:
            cx_lo, cx_hi = 1, max(2, W - 1)
        if cy_lo >= cy_hi:
            cy_lo, cy_hi = 1, max(2, H - 1)
        cx = random.randint(cx_lo, cx_hi)
        cy = random.randint(cy_lo, cy_hi)

        Y, X = np.ogrid[:H, :W]
        ellipse_mask = ((X - cx) ** 2 / rx ** 2 + (Y - cy) ** 2 / ry ** 2) <= 1

        # Add texture noise
        noise = np.random.randint(-30, 30, (H, W, 3))
        crown_img = np.clip(crown_color + noise, 0, 255).astype(np.uint8)
        image[ellipse_mask] = crown_img[ellipse_mask]
        mask[ellipse_mask] = 1

        area_m2 = float(np.pi * rx * ry)  # pixel area treated as m²
        # Allometric AGB estimate (simplified)
        allo = {"palm": (-2.3, 0.9), "mango": (-1.8, 0.85), "other": (-2.0, 0.88)}
        a, b = allo[sp]
        agb_kg = float(np.exp(a + b * np.log(max(area_m2, 0.1)))) + np.random.normal(0, 5)

        trees.append({
            "cx": cx, "cy": cy, "rx": rx, "ry": ry,
            "species": sp,
            "area_m2": area_m2,
            "agb_kg": max(agb_kg, 1.0),
            "bbox": [max(0, cx - rx), max(0, cy - ry), min(W, cx + rx), min(H, cy + ry)],
        })

    return image, mask, trees


def save_segmentation_data(
    output_dir: str, n_images: int = 50, H: int = 512, W: int = 512
) -> None:
    out = Path(output_dir)
    img_dir = out / "images"
    mask_dir = out / "masks"
    img_dir.mkdir(parents=True, exist_ok=True)
    mask_dir.mkdir(parents=True, exist_ok=True)

    for i in range(n_images):
        image, mask, _ = make_crown_image(H, W, n_trees=random.randint(5, 20))
        cv2.imwrite(str(img_dir / f"img_{i:04d}.png"), cv2.cvtColor(image, cv2.COLOR_RGB2BGR))
        cv2.imwrite(str(mask_dir / f"img_{i:04d}.png"), mask * 255)

    print(f"[OK] Saved {n_images} segmentation samples to {out}")


def save_yolo_detection_data(
    output_dir: str, n_images: int = 50, H: int = 512, W: int = 512
) -> None:
    for split in ["train", "val", "test"]:
        (Path(output_dir) / split / "images").mkdir(parents=True, exist_ok=True)
        (Path(output_dir) / split / "labels").mkdir(parents=True, exist_ok=True)

    splits = {"train": int(0.7 * n_images), "val": int(0.15 * n_images), "test": n_images}
    idx = 0
    for split, count in splits.items():
        for j in range(count):
            image, _, trees = make_crown_image(H, W, n_trees=random.randint(3, 18))
            img_path = Path(output_dir) / split / "images" / f"{idx:05d}.png"
            lbl_path = Path(output_dir) / split / "labels" / f"{idx:05d}.txt"
            cv2.imwrite(str(img_path), cv2.cvtColor(image, cv2.COLOR_RGB2BGR))

            lines = []
            for t in trees:
                x1, y1, x2, y2 = t["bbox"]
                cx = (x1 + x2) / 2 / W
                cy = (y1 + y2) / 2 / H
                bw = (x2 - x1) / W
                bh = (y2 - y1) / H
                lines.append(f"0 {cx:.6f} {cy:.6f} {bw:.6f} {bh:.6f}")
            lbl_path.write_text("\n".join(lines))
            idx += 1

    # Write data.yaml
    yaml_path = Path(output_dir) / "data.yaml"
    yaml_path.write_text(
        f"path: {Path(output_dir).absolute()}\n"
        f"train: train/images\n"
        f"val: val/images\n"
        f"test: test/images\n"
        f"nc: 1\nnames: [crown]\n"
    )
    print(f"[OK] Saved {n_images} YOLO detection samples to {output_dir}")


def save_classification_patches(
    output_dir: str, n_per_class: int = 200, patch_size: int = 128
) -> None:
    species = ["palm", "mango", "other"]
    for sp in species:
        (Path(output_dir) / sp).mkdir(parents=True, exist_ok=True)

    for sp in species:
        for i in range(n_per_class):
            image, _, trees = make_crown_image(patch_size, patch_size, n_trees=1, species=[sp])
            if trees:
                t = trees[0]
                x1, y1, x2, y2 = [int(v) for v in t["bbox"]]
                patch = image[max(0, y1):min(patch_size, y2), max(0, x1):min(patch_size, x2)]
                if patch.size > 0:
                    patch = cv2.resize(patch, (patch_size, patch_size))
                    cv2.imwrite(
                        str(Path(output_dir) / sp / f"{i:04d}.png"),
                        cv2.cvtColor(patch, cv2.COLOR_RGB2BGR),
                    )

    print(f"[OK] Saved {n_per_class * len(species)} classification patches to {output_dir}")


def save_biomass_table(output_dir: str, n_trees: int = 500) -> None:
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    species_list = ["palm", "mango", "other"]
    allo = {
        "palm": (-2.3, 0.9),
        "mango": (-1.8, 0.85),
        "other": (-2.0, 0.88),
    }

    records = []
    for i in range(n_trees):
        sp = random.choice(species_list)
        area_m2 = np.random.uniform(20, 300)
        rx = np.sqrt(area_m2 / np.pi)
        a, b = allo[sp]
        agb_true = np.exp(a + b * np.log(area_m2))
        agb_noisy = agb_true * np.exp(np.random.normal(0, 0.2))
        ndvi_mean = np.random.uniform(0.3, 0.8)

        records.append({
            "tree_id": i,
            "species": sp,
            "species_id": species_list.index(sp),
            "area_m2": round(area_m2, 2),
            "diameter_m": round(2 * rx, 2),
            "circularity": round(np.random.uniform(0.6, 0.95), 3),
            "compactness": round(np.random.uniform(0.5, 0.9), 3),
            "elongation": round(np.random.uniform(1.0, 2.5), 3),
            "ndvi_mean": round(ndvi_mean, 3),
            "ndvi_std": round(np.random.uniform(0.02, 0.15), 3),
            "evi_mean": round(ndvi_mean * 0.9 + np.random.normal(0, 0.05), 3),
            "exg_mean": round(np.random.uniform(0.05, 0.25), 3),
            "agb_kg": round(agb_noisy, 2),
        })

    import csv
    csv_path = Path(output_dir) / "biomass_features.csv"
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)
    print(f"[OK] Saved {n_trees} biomass training samples to {csv_path}")


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic training data")
    parser.add_argument("--n_images", type=int, default=50)
    parser.add_argument("--n_trees", type=int, default=500)
    parser.add_argument("--n_per_class", type=int, default=200)
    parser.add_argument("--image_size", type=int, default=512)
    parser.add_argument("--output_root", default="data/samples")
    args = parser.parse_args()

    print("Generating synthetic data for pipeline testing...")
    save_segmentation_data(f"{args.output_root}/segmentation", args.n_images, args.image_size, args.image_size)
    save_yolo_detection_data(f"{args.output_root}/detection", args.n_images, args.image_size, args.image_size)
    save_classification_patches(f"{args.output_root}/classification", args.n_per_class, 128)
    save_biomass_table(f"{args.output_root}/biomass", args.n_trees)
    print("\n[OK] All synthetic data generated. See data/samples/")


if __name__ == "__main__":
    main()

