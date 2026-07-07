"""
Vision Transformer (DeiT/ViT) for tree species classification.
Uses timm as the primary backend.
"""
import torch
import torch.nn as nn

try:
    import timm
    TIMM_AVAILABLE = True
except ImportError:
    TIMM_AVAILABLE = False

from src.utils.logging_utils import get_logger

logger = get_logger(__name__)

# Recommended model variants (smaller → larger, ascending compute):
VIT_VARIANTS = {
    "deit_small": "deit_small_patch16_224",
    "deit_base": "deit_base_patch16_224",
    "vit_small": "vit_small_patch16_224",
    "vit_base": "vit_base_patch16_224",
    "swin_small": "swin_small_patch4_window7_224",
}


class ViTClassifier(nn.Module):
    def __init__(
        self,
        variant: str = "deit_small",
        n_classes: int = 3,
        pretrained: bool = True,
        img_size: int = 224,
        dropout: float = 0.1,
    ):
        super().__init__()
        if not TIMM_AVAILABLE:
            raise ImportError("timm is required for ViT: pip install timm")

        model_name = VIT_VARIANTS.get(variant, variant)
        self.backbone = timm.create_model(
            model_name,
            pretrained=pretrained,
            num_classes=0,
            img_size=img_size,
            drop_rate=dropout,
        )
        in_features = self.backbone.num_features
        self.head = nn.Linear(in_features, n_classes)

        logger.info(f"Built ViT classifier: {model_name} (pretrained={pretrained})")

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.head(self.backbone(x))

    def freeze_backbone(self) -> None:
        for p in self.backbone.parameters():
            p.requires_grad = False

    def unfreeze_backbone(self) -> None:
        for p in self.backbone.parameters():
            p.requires_grad = True


def build_vit(
    variant: str = "deit_small",
    n_classes: int = 3,
    pretrained: bool = True,
) -> ViTClassifier:
    return ViTClassifier(variant=variant, n_classes=n_classes, pretrained=pretrained)


class ClassificationTrainer:
    """Generic trainer for all species classifiers."""

    def __init__(
        self,
        model: nn.Module,
        device: str = "cpu",
        n_classes: int = 3,
        class_weights: torch.Tensor = None,
    ):
        self.model = model
        self.device = torch.device(device)
        self.model.to(self.device)
        self.n_classes = n_classes

        if class_weights is not None:
            class_weights = class_weights.to(self.device)
        self.criterion = nn.CrossEntropyLoss(weight=class_weights, label_smoothing=0.1)

    def train_one_epoch(self, loader, optimizer) -> dict:
        self.model.train()
        total_loss, correct, total = 0.0, 0, 0
        for batch in loader:
            imgs = batch["image"].to(self.device)
            labels = batch["label"].to(self.device)
            logits = self.model(imgs)
            loss = self.criterion(logits, labels)
            optimizer.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(self.model.parameters(), 1.0)
            optimizer.step()
            total_loss += loss.item() * len(imgs)
            correct += (logits.argmax(1) == labels).sum().item()
            total += len(imgs)
        return {"loss": total_loss / total, "accuracy": correct / total}

    @torch.no_grad()
    def evaluate(self, loader) -> dict:
        self.model.eval()
        all_preds, all_labels = [], []
        total_loss = 0.0
        for batch in loader:
            imgs = batch["image"].to(self.device)
            labels = batch["label"].to(self.device)
            logits = self.model(imgs)
            loss = self.criterion(logits, labels)
            total_loss += loss.item() * len(imgs)
            all_preds.extend(logits.argmax(1).cpu().numpy())
            all_labels.extend(labels.cpu().numpy())

        from sklearn.metrics import f1_score, accuracy_score, classification_report
        import numpy as np

        preds = np.array(all_preds)
        labels = np.array(all_labels)
        return {
            "loss": total_loss / len(labels),
            "accuracy": accuracy_score(labels, preds),
            "f1_macro": f1_score(labels, preds, average="macro", zero_division=0),
            "report": classification_report(labels, preds, zero_division=0),
        }
