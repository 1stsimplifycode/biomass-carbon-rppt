"""
PyTorch Dataset classes for all pipeline stages.
"""
import os
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

import cv2
import numpy as np
import torch
from torch.utils.data import Dataset

from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


class SegmentationDataset(Dataset):
    """
    Dataset for vegetation/crown segmentation.
    Expects paired (image, mask) files.
    """

    def __init__(
        self,
        image_dir: str,
        mask_dir: str,
        transform: Optional[Callable] = None,
        image_ext: str = ".tif",
        mask_ext: str = ".png",
    ):
        self.image_dir = Path(image_dir)
        self.mask_dir = Path(mask_dir)
        self.transform = transform
        self.image_files = sorted(self.image_dir.glob(f"*{image_ext}"))
        logger.info(f"SegmentationDataset: {len(self.image_files)} samples")

    def __len__(self) -> int:
        return len(self.image_files)

    def __getitem__(self, idx: int) -> Dict[str, torch.Tensor]:
        img_path = self.image_files[idx]
        mask_path = self.mask_dir / (img_path.stem + ".png")

        image = cv2.imread(str(img_path))
        if image is None:
            image = np.zeros((512, 512, 3), dtype=np.uint8)
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

        if mask_path.exists():
            mask = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)
        else:
            mask = np.zeros(image.shape[:2], dtype=np.uint8)

        if self.transform:
            augmented = self.transform(image=image, mask=mask)
            image = augmented["image"]
            mask = augmented["mask"]
        else:
            image = torch.from_numpy(image.transpose(2, 0, 1)).float() / 255.0
            mask = torch.from_numpy(mask).long()

        return {"image": image, "mask": mask, "path": str(img_path)}


class CrownPatchDataset(Dataset):
    """
    Dataset for species classification using extracted crown patches.
    Expects images organised as: root/species_name/patch_*.jpg
    """

    CLASSES = ["palm", "mango", "other"]

    def __init__(
        self,
        root_dir: str,
        transform: Optional[Callable] = None,
        patch_size: int = 128,
    ):
        self.root = Path(root_dir)
        self.transform = transform
        self.patch_size = patch_size
        self.samples: List[Tuple[Path, int]] = []

        for cls_idx, cls_name in enumerate(self.CLASSES):
            cls_dir = self.root / cls_name
            if cls_dir.exists():
                for img_path in cls_dir.glob("*.jpg"):
                    self.samples.append((img_path, cls_idx))
                for img_path in cls_dir.glob("*.png"):
                    self.samples.append((img_path, cls_idx))
                for img_path in cls_dir.glob("*.tif"):
                    self.samples.append((img_path, cls_idx))

        logger.info(f"CrownPatchDataset: {len(self.samples)} patches in {root_dir}")

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int) -> Dict:
        path, label = self.samples[idx]
        img = cv2.imread(str(path))
        if img is None:
            img = np.zeros((self.patch_size, self.patch_size, 3), dtype=np.uint8)
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        img = cv2.resize(img, (self.patch_size, self.patch_size))

        if self.transform:
            augmented = self.transform(image=img)
            img = augmented["image"]
        else:
            img = torch.from_numpy(img.transpose(2, 0, 1)).float() / 255.0

        return {"image": img, "label": torch.tensor(label, dtype=torch.long)}


class BiomassDataset(Dataset):
    """
    Tabular dataset for biomass regression.
    Each sample is a feature vector derived from crown metrics.
    """

    def __init__(self, features: np.ndarray, targets: np.ndarray):
        assert len(features) == len(targets), "Feature/target length mismatch"
        self.X = torch.from_numpy(features.astype(np.float32))
        self.y = torch.from_numpy(targets.astype(np.float32))

    def __len__(self) -> int:
        return len(self.X)

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, torch.Tensor]:
        return self.X[idx], self.y[idx]


class SyntheticSegmentationDataset(Dataset):
    """
    Generates random synthetic data for testing the segmentation pipeline
    without downloading real imagery.
    """

    def __init__(
        self,
        n_samples: int = 100,
        image_size: int = 512,
        n_channels: int = 3,
        transform: Optional[Callable] = None,
    ):
        self.n_samples = n_samples
        self.image_size = image_size
        self.n_channels = n_channels
        self.transform = transform
        np.random.seed(42)

    def __len__(self) -> int:
        return self.n_samples

    def __getitem__(self, idx: int) -> Dict:
        np.random.seed(idx)
        h = w = self.image_size
        image = np.random.randint(0, 256, (h, w, self.n_channels), dtype=np.uint8)
        mask = np.zeros((h, w), dtype=np.uint8)
        # Simulate tree crowns as random ellipses
        n_trees = np.random.randint(3, 15)
        for _ in range(n_trees):
            cx, cy = np.random.randint(50, w - 50), np.random.randint(50, h - 50)
            rx, ry = np.random.randint(15, 50), np.random.randint(15, 50)
            Y, X = np.ogrid[:h, :w]
            ellipse = ((X - cx) ** 2 / rx ** 2 + (Y - cy) ** 2 / ry ** 2) <= 1
            mask[ellipse] = 1

        if self.transform:
            augmented = self.transform(image=image, mask=mask)
            image = augmented["image"]
            mask = augmented["mask"]
        else:
            image = torch.from_numpy(image.transpose(2, 0, 1)).float() / 255.0
            mask = torch.from_numpy(mask).long()

        return {"image": image, "mask": mask, "path": f"synthetic_{idx}"}
