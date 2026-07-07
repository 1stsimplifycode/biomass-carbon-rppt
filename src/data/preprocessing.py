"""
Image preprocessing pipeline for satellite imagery.
Handles radiometric normalization, cloud masking, tiling, and augmentation.
"""
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

try:
    import albumentations as A
    from albumentations.pytorch import ToTensorV2
    ALBUMENTATIONS_AVAILABLE = True
except ImportError:
    ALBUMENTATIONS_AVAILABLE = False

from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


class ImagePreprocessor:
    """Handles preprocessing of VHR satellite imagery tiles."""

    def __init__(
        self,
        target_size: Tuple[int, int] = (512, 512),
        normalize: bool = True,
        mean: Tuple[float, ...] = (0.485, 0.456, 0.406),
        std: Tuple[float, ...] = (0.229, 0.224, 0.225),
    ):
        self.target_size = target_size
        self.normalize = normalize
        self.mean = np.array(mean)
        self.std = np.array(std)

    def normalize_image(self, image: np.ndarray) -> np.ndarray:
        """Normalize pixel values to [0,1] and apply mean/std normalization."""
        img = image.astype(np.float32)
        if img.max() > 1.0:
            img = img / 255.0
        if self.normalize:
            img = (img - self.mean) / self.std
        return img

    def resize(self, image: np.ndarray, mask: Optional[np.ndarray] = None):
        """Resize image (and optional mask) to target size."""
        h, w = self.target_size
        img_r = cv2.resize(image, (w, h), interpolation=cv2.INTER_LINEAR)
        if mask is not None:
            msk_r = cv2.resize(mask, (w, h), interpolation=cv2.INTER_NEAREST)
            return img_r, msk_r
        return img_r

    def tile_image(
        self,
        image: np.ndarray,
        tile_size: int = 512,
        stride: int = 256,
    ) -> List[Tuple[np.ndarray, Tuple[int, int, int, int]]]:
        """
        Tile a large image into overlapping patches.
        Returns list of (tile, (r1, c1, r2, c2)) tuples.
        """
        H, W = image.shape[:2]
        tiles = []
        for r in range(0, H - tile_size + 1, stride):
            for c in range(0, W - tile_size + 1, stride):
                tile = image[r : r + tile_size, c : c + tile_size]
                tiles.append((tile, (r, c, r + tile_size, c + tile_size)))
        return tiles

    def reconstruct_from_tiles(
        self,
        tiles: List[np.ndarray],
        coords: List[Tuple[int, int, int, int]],
        H: int,
        W: int,
        n_classes: int = 1,
    ) -> np.ndarray:
        """Merge overlapping tile predictions by averaging."""
        output = np.zeros((H, W, n_classes), dtype=np.float32)
        count = np.zeros((H, W, 1), dtype=np.float32)
        for tile, (r1, c1, r2, c2) in zip(tiles, coords):
            if tile.ndim == 2:
                tile = tile[..., np.newaxis]
            output[r1:r2, c1:c2] += tile
            count[r1:r2, c1:c2] += 1.0
        count = np.maximum(count, 1.0)
        return output / count

    @staticmethod
    def cloud_mask_ndvi(ndvi: np.ndarray, threshold: float = -0.1) -> np.ndarray:
        """Simple cloud/shadow mask: pixels below NDVI threshold are flagged."""
        return (ndvi < threshold).astype(np.uint8)

    @staticmethod
    def percent_cloud_cover(cloud_mask: np.ndarray) -> float:
        return float(cloud_mask.mean()) * 100.0


def get_train_augmentations(target_size: int = 512) -> "A.Compose":
    if not ALBUMENTATIONS_AVAILABLE:
        raise ImportError("albumentations is required for augmentations")
    return A.Compose(
        [
            A.RandomResizedCrop(height=target_size, width=target_size, scale=(0.7, 1.0)),
            A.HorizontalFlip(p=0.5),
            A.VerticalFlip(p=0.5),
            A.RandomRotate90(p=0.5),
            A.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.2, hue=0.05, p=0.5),
            A.GaussianBlur(blur_limit=(3, 7), p=0.2),
            A.GaussNoise(var_limit=(5.0, 30.0), p=0.2),
            A.Normalize(mean=(0.485, 0.456, 0.406), std=(0.229, 0.224, 0.225)),
            ToTensorV2(),
        ]
    )


def get_val_augmentations(target_size: int = 512) -> "A.Compose":
    if not ALBUMENTATIONS_AVAILABLE:
        raise ImportError("albumentations is required for augmentations")
    return A.Compose(
        [
            A.Resize(height=target_size, width=target_size),
            A.Normalize(mean=(0.485, 0.456, 0.406), std=(0.229, 0.224, 0.225)),
            ToTensorV2(),
        ]
    )
