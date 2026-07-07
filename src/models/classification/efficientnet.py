"""
EfficientNet-B3 fine-tuned for tree species classification.
"""
import torch
import torch.nn as nn

try:
    import timm
    TIMM_AVAILABLE = True
except ImportError:
    TIMM_AVAILABLE = False

try:
    from torchvision.models import efficientnet_b3, EfficientNet_B3_Weights
    TORCHVISION_AVAILABLE = True
except ImportError:
    TORCHVISION_AVAILABLE = False

from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


class EfficientNetClassifier(nn.Module):
    def __init__(
        self,
        variant: str = "efficientnet_b3",
        n_classes: int = 3,
        pretrained: bool = True,
        dropout: float = 0.3,
    ):
        super().__init__()
        if TIMM_AVAILABLE:
            self.backbone = timm.create_model(variant, pretrained=pretrained, num_classes=0)
            in_features = self.backbone.num_features
        elif TORCHVISION_AVAILABLE:
            weights = EfficientNet_B3_Weights.DEFAULT if pretrained else None
            base = efficientnet_b3(weights=weights)
            in_features = base.classifier[1].in_features
            base.classifier = nn.Identity()
            self.backbone = base
        else:
            raise ImportError("Install timm or torchvision")

        self.head = nn.Sequential(
            nn.Dropout(dropout),
            nn.Linear(in_features, n_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.head(self.backbone(x))

    def freeze_backbone(self) -> None:
        for p in self.backbone.parameters():
            p.requires_grad = False

    def unfreeze_backbone(self) -> None:
        for p in self.backbone.parameters():
            p.requires_grad = True


def build_efficientnet(n_classes: int = 3, pretrained: bool = True) -> EfficientNetClassifier:
    model = EfficientNetClassifier(n_classes=n_classes, pretrained=pretrained)
    logger.info(f"Built EfficientNet-B3 classifier (n_classes={n_classes})")
    return model
