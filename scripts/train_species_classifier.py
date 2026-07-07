"""
Phase 5: Train species classifiers (ResNet50, EfficientNet-B3, ViT).

Usage:
    python scripts/train_species_classifier.py --model resnet50 --epochs 30
    python scripts/train_species_classifier.py --model all --use_synthetic
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
import torch
from torch.optim import AdamW
from torch.optim.lr_scheduler import CosineAnnealingLR
from torch.utils.data import DataLoader, random_split

from src.data.dataset import CrownPatchDataset
from src.models.classification.resnet import build_resnet50
from src.models.classification.efficientnet import build_efficientnet
from src.models.classification.vit import build_vit, ClassificationTrainer
from src.evaluation.metrics import ClassificationMetrics
from src.visualization.plots import plot_confusion_matrix, plot_training_history
from src.utils.io_utils import ensure_dir, save_json
from src.utils.logging_utils import get_logger

logger = get_logger(__name__, "experiments/logs/species_classification.log")
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
CLASSES = ["palm", "mango", "other"]


def build_dataset(data_root: str, use_synthetic: bool):
    data_dir = Path(data_root)
    if not data_dir.exists() or use_synthetic:
        logger.info("Generating synthetic species patches...")
        from scripts.generate_synthetic_data import save_classification_patches
        save_classification_patches(str(data_dir), n_per_class=100)

    return CrownPatchDataset(str(data_dir), patch_size=128)


def run_training(model_name: str, model, data_dir: str, args) -> dict:
    dataset = build_dataset(data_dir, args.use_synthetic)
    n_val = max(1, int(0.2 * len(dataset)))
    n_train = len(dataset) - n_val
    train_ds, val_ds = random_split(dataset, [n_train, n_val],
                                     generator=torch.Generator().manual_seed(42))

    train_loader = DataLoader(train_ds, batch_size=args.batch_size, shuffle=True, num_workers=0)
    val_loader = DataLoader(val_ds, batch_size=args.batch_size, shuffle=False, num_workers=0)

    trainer = ClassificationTrainer(model, device=DEVICE, n_classes=3)
    optimizer = AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    scheduler = CosineAnnealingLR(optimizer, T_max=args.epochs)

    best_f1 = 0.0
    train_losses, val_f1s = [], []

    for epoch in range(1, args.epochs + 1):
        train_metrics = trainer.train_one_epoch(train_loader, optimizer)
        val_metrics = trainer.evaluate(val_loader)
        scheduler.step()

        train_losses.append(train_metrics["loss"])
        val_f1s.append(val_metrics["f1_macro"])

        logger.info(
            f"[{model_name}] Epoch {epoch}/{args.epochs} | "
            f"Train Loss: {train_metrics['loss']:.4f} | "
            f"Val Acc: {val_metrics['accuracy']:.4f} | F1: {val_metrics['f1_macro']:.4f}"
        )

        if val_metrics["f1_macro"] > best_f1:
            best_f1 = val_metrics["f1_macro"]
            torch.save(model.state_dict(), f"outputs/models/{model_name}_best.pth")

    # Final eval
    final = trainer.evaluate(val_loader)
    logger.info(f"[{model_name}] Final: Acc={final['accuracy']:.4f}, F1={final['f1_macro']:.4f}")
    logger.info(f"\n{final['report']}")

    plot_training_history(train_losses, val_f1s, metric_name="Loss / F1",
                          save_name=f"{model_name}_training_history.png")

    return {"accuracy": final["accuracy"], "f1_macro": final["f1_macro"]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", choices=["resnet50", "efficientnet", "vit", "all"], default="resnet50")
    parser.add_argument("--epochs", type=int, default=30)
    parser.add_argument("--batch_size", type=int, default=32)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--data_dir", default="data/samples/classification")
    parser.add_argument("--use_synthetic", action="store_true")
    args = parser.parse_args()

    ensure_dir("outputs/models")
    ensure_dir("outputs/reports")

    all_results = {}

    model_builders = {
        "resnet50": lambda: build_resnet50(n_classes=3),
        "efficientnet": lambda: build_efficientnet(n_classes=3),
        "vit": lambda: build_vit(variant="deit_small", n_classes=3),
    }

    models_to_train = list(model_builders.keys()) if args.model == "all" else [args.model]

    for model_name in models_to_train:
        logger.info(f"=== Training {model_name} ===")
        try:
            model = model_builders[model_name]()
            results = run_training(model_name, model, args.data_dir, args)
            all_results[model_name] = results
        except Exception as e:
            logger.error(f"{model_name} failed: {e}")
            import traceback
            traceback.print_exc()

    save_json(all_results, "outputs/reports/species_classification_results.json")

    print("\n=== Species Classification Model Comparison ===")
    print(f"{'Model':<20} {'Accuracy':>12} {'F1 Macro':>12}")
    print("-" * 48)
    for m, r in all_results.items():
        print(f"{m:<20} {r.get('accuracy', 0):>12.4f} {r.get('f1_macro', 0):>12.4f}")

    print("\n[OK] Results saved to outputs/reports/species_classification_results.json")


if __name__ == "__main__":
    main()

