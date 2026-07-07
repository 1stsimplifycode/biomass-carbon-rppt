"""
Mask R-CNN trainer for individual tree crown instance segmentation.
"""
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Dataset

try:
    import torchvision
    from torchvision.models.detection import maskrcnn_resnet50_fpn_v2, MaskRCNN_ResNet50_FPN_V2_Weights
    from torchvision.models.detection.faster_rcnn import FastRCNNPredictor
    from torchvision.models.detection.mask_rcnn import MaskRCNNPredictor
    TORCHVISION_AVAILABLE = True
except ImportError:
    TORCHVISION_AVAILABLE = False

from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


class MaskRCNNTrainer:
    """
    Fine-tunes Mask R-CNN on tree crown annotations.
    Input: COCO-format annotations.
    """

    def __init__(
        self,
        n_classes: int = 2,
        pretrained: bool = True,
        device: str = "cpu",
        output_dir: str = "outputs/models/maskrcnn",
    ):
        if not TORCHVISION_AVAILABLE:
            raise ImportError("torchvision is required: pip install torchvision")

        self.n_classes = n_classes
        self.device = torch.device(device)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        weights = MaskRCNN_ResNet50_FPN_V2_Weights.DEFAULT if pretrained else None
        self.model = maskrcnn_resnet50_fpn_v2(weights=weights)
        self._replace_heads()
        self.model.to(self.device)
        logger.info(f"Mask R-CNN built (n_classes={n_classes}, pretrained={pretrained})")

    def _replace_heads(self) -> None:
        in_features = self.model.roi_heads.box_predictor.cls_score.in_features
        self.model.roi_heads.box_predictor = FastRCNNPredictor(in_features, self.n_classes)

        in_features_mask = self.model.roi_heads.mask_predictor.conv5_mask.in_channels
        hidden_layer = 256
        self.model.roi_heads.mask_predictor = MaskRCNNPredictor(
            in_features_mask, hidden_layer, self.n_classes
        )

    def train_one_epoch(
        self,
        data_loader: DataLoader,
        optimizer: torch.optim.Optimizer,
        epoch: int,
    ) -> float:
        self.model.train()
        total_loss = 0.0
        for batch_idx, (images, targets) in enumerate(data_loader):
            images = [img.to(self.device) for img in images]
            targets = [{k: v.to(self.device) for k, v in t.items()} for t in targets]

            loss_dict = self.model(images, targets)
            losses = sum(loss_dict.values())

            optimizer.zero_grad()
            losses.backward()
            nn.utils.clip_grad_norm_(self.model.parameters(), 1.0)
            optimizer.step()
            total_loss += losses.item()

            if batch_idx % 10 == 0:
                logger.info(
                    f"Epoch {epoch} | Batch {batch_idx}/{len(data_loader)} | Loss: {losses.item():.4f}"
                )
        return total_loss / len(data_loader)

    def train(
        self,
        train_loader: DataLoader,
        val_loader: Optional[DataLoader] = None,
        epochs: int = 20,
        lr: float = 0.005,
        momentum: float = 0.9,
        weight_decay: float = 0.0005,
        lr_step_size: int = 5,
        lr_gamma: float = 0.1,
    ) -> List[float]:
        params = [p for p in self.model.parameters() if p.requires_grad]
        optimizer = torch.optim.SGD(params, lr=lr, momentum=momentum, weight_decay=weight_decay)
        scheduler = torch.optim.lr_scheduler.StepLR(optimizer, lr_step_size, lr_gamma)

        losses = []
        for epoch in range(1, epochs + 1):
            loss = self.train_one_epoch(train_loader, optimizer, epoch)
            losses.append(loss)
            scheduler.step()
            logger.info(f"Epoch {epoch}/{epochs} | Avg Loss: {loss:.4f}")
            self.save(self.output_dir / f"maskrcnn_epoch{epoch}.pth")
        return losses

    def predict(
        self, images: List[torch.Tensor], conf_threshold: float = 0.5
    ) -> List[Dict]:
        self.model.eval()
        with torch.no_grad():
            imgs = [img.to(self.device) for img in images]
            outputs = self.model(imgs)
        results = []
        for out in outputs:
            keep = out["scores"] >= conf_threshold
            results.append(
                {
                    "boxes": out["boxes"][keep].cpu().numpy(),
                    "labels": out["labels"][keep].cpu().numpy(),
                    "scores": out["scores"][keep].cpu().numpy(),
                    "masks": out["masks"][keep].cpu().numpy(),
                }
            )
        return results

    def save(self, path: Path) -> None:
        torch.save(self.model.state_dict(), str(path))

    def load(self, path: str) -> None:
        state = torch.load(path, map_location=self.device)
        self.model.load_state_dict(state)
        logger.info(f"Loaded Mask R-CNN weights from {path}")
