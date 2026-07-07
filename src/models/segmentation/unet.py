"""
U-Net implementation with configurable encoder backbone.
Uses segmentation-models-pytorch when available, falls back to custom impl.
"""
from typing import List, Optional

import torch
import torch.nn as nn
import torch.nn.functional as F

try:
    import segmentation_models_pytorch as smp
    SMP_AVAILABLE = True
except ImportError:
    SMP_AVAILABLE = False

from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


# --------------- Custom lightweight U-Net (no external deps) ---------------

class DoubleConv(nn.Module):
    def __init__(self, in_ch: int, out_ch: int):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv2d(in_ch, out_ch, 3, padding=1, bias=False),
            nn.BatchNorm2d(out_ch),
            nn.ReLU(inplace=True),
            nn.Conv2d(out_ch, out_ch, 3, padding=1, bias=False),
            nn.BatchNorm2d(out_ch),
            nn.ReLU(inplace=True),
        )

    def forward(self, x):
        return self.net(x)


class Down(nn.Module):
    def __init__(self, in_ch: int, out_ch: int):
        super().__init__()
        self.net = nn.Sequential(nn.MaxPool2d(2), DoubleConv(in_ch, out_ch))

    def forward(self, x):
        return self.net(x)


class Up(nn.Module):
    """
    Upsampling block: bilinear upsample of x1, concat with skip x2, then DoubleConv.
    in_ch = channels(x1) + channels(x2)
    """
    def __init__(self, in_ch: int, out_ch: int, bilinear: bool = True):
        super().__init__()
        self.up = nn.Upsample(scale_factor=2, mode="bilinear", align_corners=True)
        self.conv = DoubleConv(in_ch, out_ch)

    def forward(self, x1, x2):
        x1 = self.up(x1)
        # Pad if spatial shapes differ by 1 pixel
        dy = x2.shape[2] - x1.shape[2]
        dx = x2.shape[3] - x1.shape[3]
        if dy > 0 or dx > 0:
            x1 = F.pad(x1, [dx // 2, dx - dx // 2, dy // 2, dy - dy // 2])
        return self.conv(torch.cat([x2, x1], dim=1))


class UNet(nn.Module):
    """
    Custom U-Net with correct channel computation.
    Args:
        n_channels: input channels
        n_classes: output classes
        features: channel sizes for each encoder level
    """

    def __init__(
        self,
        n_channels: int = 3,
        n_classes: int = 1,
        features: List[int] = [64, 128, 256, 512],
    ):
        super().__init__()
        self.inc = DoubleConv(n_channels, features[0])
        self.downs = nn.ModuleList(
            [Down(features[i], features[i + 1]) for i in range(len(features) - 1)]
        )
        self.bottleneck = Down(features[-1], features[-1] * 2)

        # Decoder: for each level, in_ch = (prev output channels) + (skip channels)
        self.ups = nn.ModuleList()
        prev_ch = features[-1] * 2  # bottleneck output
        for f in reversed(features):
            self.ups.append(Up(prev_ch + f, f))
            prev_ch = f

        self.outc = nn.Conv2d(features[0], n_classes, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        skips = [self.inc(x)]
        for down in self.downs:
            skips.append(down(skips[-1]))
        x = self.bottleneck(skips[-1])
        for up, s in zip(self.ups, reversed(skips)):
            x = up(x, s)
        return self.outc(x)


def build_unet(
    n_channels: int = 3,
    n_classes: int = 1,
    encoder: str = "resnet34",
    pretrained: bool = True,
    use_smp: bool = True,
) -> nn.Module:
    """
    Build U-Net. Uses segmentation-models-pytorch if available for
    pretrained encoders; falls back to custom lightweight U-Net.
    """
    if use_smp and SMP_AVAILABLE:
        weights = "imagenet" if pretrained else None
        model = smp.Unet(
            encoder_name=encoder,
            encoder_weights=weights,
            in_channels=n_channels,
            classes=n_classes,
            activation=None,
        )
        logger.info(f"Built SMP U-Net with {encoder} encoder (pretrained={pretrained})")
    else:
        model = UNet(n_channels=n_channels, n_classes=n_classes)
        logger.info("Built custom lightweight U-Net (no pretrained encoder)")
    return model


class DiceLoss(nn.Module):
    def __init__(self, smooth: float = 1.0):
        super().__init__()
        self.smooth = smooth

    def forward(self, pred: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
        pred = torch.sigmoid(pred).view(-1)
        target = target.view(-1).float()
        intersection = (pred * target).sum()
        return 1 - (2 * intersection + self.smooth) / (pred.sum() + target.sum() + self.smooth)


class BCEDiceLoss(nn.Module):
    def __init__(self, bce_weight: float = 0.5):
        super().__init__()
        self.bce = nn.BCEWithLogitsLoss()
        self.dice = DiceLoss()
        self.w = bce_weight

    def forward(self, pred: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
        return self.w * self.bce(pred, target.float()) + (1 - self.w) * self.dice(pred, target)
