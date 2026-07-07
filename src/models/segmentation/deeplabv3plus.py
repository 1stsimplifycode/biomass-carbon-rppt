"""
DeepLabV3+ implementation using segmentation-models-pytorch or torchvision.
"""
import torch
import torch.nn as nn

try:
    import segmentation_models_pytorch as smp
    SMP_AVAILABLE = True
except ImportError:
    SMP_AVAILABLE = False

try:
    from torchvision.models.segmentation import deeplabv3_resnet50, DeepLabV3_ResNet50_Weights
    TORCHVISION_AVAILABLE = True
except ImportError:
    TORCHVISION_AVAILABLE = False

from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


class DeepLabV3Plus(nn.Module):
    """
    Wrapper around SMP or torchvision DeepLabV3 for vegetation segmentation.
    """

    def __init__(self, model: nn.Module, n_classes: int = 1):
        super().__init__()
        self.model = model
        self.n_classes = n_classes

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out = self.model(x)
        if isinstance(out, dict):
            return out["out"]
        return out


def build_deeplabv3plus(
    n_channels: int = 3,
    n_classes: int = 1,
    encoder: str = "resnet50",
    pretrained: bool = True,
    use_smp: bool = True,
) -> nn.Module:
    """
    Build DeepLabV3+.
    Priority: smp.DeepLabV3Plus > torchvision DeepLabV3 > custom stub.
    """
    if use_smp and SMP_AVAILABLE:
        weights = "imagenet" if pretrained else None
        model = smp.DeepLabV3Plus(
            encoder_name=encoder,
            encoder_weights=weights,
            in_channels=n_channels,
            classes=n_classes,
            activation=None,
        )
        logger.info(f"Built SMP DeepLabV3+ with {encoder} encoder (pretrained={pretrained})")
        return model

    if TORCHVISION_AVAILABLE:
        weights = DeepLabV3_ResNet50_Weights.DEFAULT if pretrained else None
        base = deeplabv3_resnet50(weights=weights)
        # Adjust classifier head for custom n_classes
        in_ch = base.classifier[4].in_channels
        base.classifier[4] = nn.Conv2d(in_ch, n_classes, kernel_size=1)
        logger.info(f"Built torchvision DeepLabV3 (pretrained={pretrained})")
        return DeepLabV3Plus(base, n_classes)

    raise RuntimeError(
        "Neither segmentation-models-pytorch nor torchvision is available. "
        "Install one: pip install segmentation-models-pytorch"
    )


class FocalLoss(nn.Module):
    """Focal loss for addressing class imbalance in segmentation."""

    def __init__(self, alpha: float = 0.25, gamma: float = 2.0):
        super().__init__()
        self.alpha = alpha
        self.gamma = gamma

    def forward(self, pred: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
        bce = nn.functional.binary_cross_entropy_with_logits(
            pred, target.float(), reduction="none"
        )
        p_t = torch.exp(-bce)
        loss = self.alpha * (1 - p_t) ** self.gamma * bce
        return loss.mean()
