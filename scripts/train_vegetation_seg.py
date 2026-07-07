"""
Phase 3: Train vegetation segmentation models (U-Net and DeepLabV3+).

Usage:
    python scripts/train_vegetation_seg.py --model unet --epochs 50
    python scripts/train_vegetation_seg.py --model deeplabv3plus --epochs 50 --use_synthetic
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
import torch
from torch.optim import AdamW
from torch.optim.lr_scheduler import CosineAnnealingLR
from torch.utils.data import DataLoader, random_split

from src.data.dataset import SegmentationDataset, SyntheticSegmentationDataset
from src.models.segmentation.unet import build_unet, BCEDiceLoss
from src.models.segmentation.deeplabv3plus import build_deeplabv3plus
from src.evaluation.metrics import SegmentationMetrics
from src.visualization.plots import plot_training_history, plot_segmentation_results
from src.utils.io_utils import ensure_dir, save_json
from src.utils.logging_utils import get_logger

logger = get_logger(__name__, "experiments/logs/vegetation_seg.log")

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


def train_one_epoch(model, loader, optimizer, criterion, device):
    model.train()
    total_loss = 0.0
    for batch in loader:
        images = batch["image"].to(device)
        masks = batch["mask"].to(device)
        logits = model(images)
        if logits.shape[1] == 1:
            logits = logits.squeeze(1)
        loss = criterion(logits, masks.float())
        optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        total_loss += loss.item()
    return total_loss / len(loader)


@torch.no_grad()
def evaluate(model, loader, device):
    model.eval()
    all_iou, all_dice = [], []
    for batch in loader:
        images = batch["image"].to(device)
        masks = batch["mask"].numpy()
        logits = model(images)
        if logits.shape[1] == 1:
            logits = logits.squeeze(1)
        preds = torch.sigmoid(logits).cpu().numpy()
        for pred, mask in zip(preds, masks):
            all_iou.append(SegmentationMetrics.iou(pred, mask))
            all_dice.append(SegmentationMetrics.dice(pred, mask))
    return {"iou": float(np.mean(all_iou)), "dice": float(np.mean(all_dice))}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", choices=["unet", "deeplabv3plus"], default="unet")
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--batch_size", type=int, default=8)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--image_dir", default="data/processed/imagery")
    parser.add_argument("--mask_dir", default="data/processed/vegetation_masks")
    parser.add_argument("--use_synthetic", action="store_true",
                        help="Use synthetic data if real data not available")
    parser.add_argument("--n_channels", type=int, default=3)
    parser.add_argument("--output_dir", default="outputs/models")
    parser.add_argument("--synthetic_n_samples", type=int, default=200,
                        help="Number of synthetic samples (only used with --use_synthetic)")
    parser.add_argument("--synthetic_image_size", type=int, default=512,
                        help="Synthetic image resolution (only used with --use_synthetic). "
                             "Lower this for a fast CPU smoke test.")
    args = parser.parse_args()

    ensure_dir(args.output_dir)
    ensure_dir("outputs/reports")
    ensure_dir("outputs/figures")

    if DEVICE == "cpu" and args.batch_size > 4:
        # At 512x512 with this model's channel depth, the retained autograd
        # graph for batch>=6 has been observed to crash the CPU process
        # (hard access violation, not a catchable OOM) on 16GB-class machines.
        # Forward-only (no_grad) inference is unaffected; only the training
        # graph exceeds the safe allocation size.
        logger.warning(
            f"CPU training: reducing batch_size {args.batch_size} -> 4 to avoid "
            "an autograd-graph memory crash observed on CPU at 512x512 resolution."
        )
        args.batch_size = 4

    logger.info(f"Training {args.model} on {DEVICE}")

    # Dataset
    img_dir = Path(args.image_dir)
    if not img_dir.exists() or not any(img_dir.iterdir() if img_dir.exists() else []) or args.use_synthetic:
        logger.info(
            f"Using synthetic segmentation dataset "
            f"(n_samples={args.synthetic_n_samples}, image_size={args.synthetic_image_size})"
        )
        dataset = SyntheticSegmentationDataset(
            n_samples=args.synthetic_n_samples, image_size=args.synthetic_image_size
        )
    else:
        dataset = SegmentationDataset(args.image_dir, args.mask_dir)

    n_val = max(1, int(0.15 * len(dataset)))
    n_test = max(1, int(0.15 * len(dataset)))
    n_train = len(dataset) - n_val - n_test
    train_ds, val_ds, _ = random_split(dataset, [n_train, n_val, n_test],
                                        generator=torch.Generator().manual_seed(42))

    train_loader = DataLoader(train_ds, batch_size=args.batch_size, shuffle=True, num_workers=0)
    val_loader = DataLoader(val_ds, batch_size=args.batch_size, shuffle=False, num_workers=0)

    # Model
    if args.model == "unet":
        model = build_unet(n_channels=args.n_channels, n_classes=1)
    else:
        model = build_deeplabv3plus(n_channels=args.n_channels, n_classes=1)
    model = model.to(DEVICE)

    optimizer = AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    scheduler = CosineAnnealingLR(optimizer, T_max=args.epochs)
    criterion = BCEDiceLoss(bce_weight=0.5)

    best_iou = 0.0
    train_losses, val_ious = [], []

    for epoch in range(1, args.epochs + 1):
        loss = train_one_epoch(model, train_loader, optimizer, criterion, DEVICE)
        metrics = evaluate(model, val_loader, DEVICE)
        scheduler.step()

        train_losses.append(loss)
        val_ious.append(metrics["iou"])

        logger.info(
            f"Epoch {epoch}/{args.epochs} | Loss: {loss:.4f} | IoU: {metrics['iou']:.4f} | Dice: {metrics['dice']:.4f}"
        )

        if metrics["iou"] > best_iou:
            best_iou = metrics["iou"]
            torch.save(model.state_dict(), f"{args.output_dir}/{args.model}_best.pth")

    # Final evaluation
    final_metrics = evaluate(model, val_loader, DEVICE)
    logger.info(f"Final validation metrics: {final_metrics}")
    save_json(final_metrics, "outputs/reports/segmentation_results.json")

    # Plots
    plot_training_history(train_losses, val_ious, metric_name="Loss / IoU",
                          save_name=f"{args.model}_training_history.png")

    logger.info(f"Best IoU: {best_iou:.4f}")
    logger.info(f"Model saved to {args.output_dir}/{args.model}_best.pth")
    print(f"\n[OK] Training complete. Best IoU = {best_iou:.4f}")


if __name__ == "__main__":
    main()

