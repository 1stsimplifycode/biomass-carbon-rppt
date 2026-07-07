"""
ResNet-50 fine-tuned for tree species classification.
"""
from typing import List, Optional, Tuple

import torch
import torch.nn as nn

try:
    from torchvision.models import resnet50, ResNet50_Weights
    TORCHVISION_AVAILABLE = True
except ImportError:
    TORCHVISION_AVAILABLE = False

try:
    import timm
    TIMM_AVAILABLE = True
except ImportError:
    TIMM_AVAILABLE = False

from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


class ResNet50Classifier(nn.Module):
    def __init__(self, n_classes: int = 3, pretrained: bool = True, dropout: float = 0.3):
        super().__init__()
        if TIMM_AVAILABLE:
            self.backbone = timm.create_model(
                "resnet50", pretrained=pretrained, num_classes=0
            )
            in_features = self.backbone.num_features
        elif TORCHVISION_AVAILABLE:
            weights = ResNet50_Weights.DEFAULT if pretrained else None
            base = resnet50(weights=weights)
            in_features = base.fc.in_features
            base.fc = nn.Identity()
            self.backbone = base
        else:
            raise ImportError("Install timm or torchvision")

        self.head = nn.Sequential(
            nn.Dropout(dropout),
            nn.Linear(in_features, 256),
            nn.ReLU(),
            nn.Dropout(dropout / 2),
            nn.Linear(256, n_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        feats = self.backbone(x)
        return self.head(feats)

    def freeze_backbone(self) -> None:
        for p in self.backbone.parameters():
            p.requires_grad = False

    def unfreeze_backbone(self) -> None:
        for p in self.backbone.parameters():
            p.requires_grad = True


def build_resnet50(n_classes: int = 3, pretrained: bool = True) -> ResNet50Classifier:
    model = ResNet50Classifier(n_classes=n_classes, pretrained=pretrained)
    logger.info(f"Built ResNet-50 classifier (n_classes={n_classes})")
    return model
