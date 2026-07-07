"""
Matplotlib/Seaborn/Plotly visualization utilities for all pipeline stages.
"""
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")  # Non-interactive backend for headless rendering
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import seaborn as sns

sns.set_theme(style="whitegrid", palette="muted")

OUTPUT_DIR = Path("outputs/figures")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def _save(fig: plt.Figure, name: str) -> str:
    path = OUTPUT_DIR / name
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return str(path)


def plot_segmentation_results(
    image: np.ndarray,
    pred_mask: np.ndarray,
    gt_mask: Optional[np.ndarray] = None,
    save_name: str = "segmentation_result.png",
) -> str:
    """Side-by-side: original image | prediction | (ground truth)."""
    ncols = 3 if gt_mask is not None else 2
    fig, axes = plt.subplots(1, ncols, figsize=(5 * ncols, 5))
    axes[0].imshow(image)
    axes[0].set_title("Input Image")
    axes[0].axis("off")

    axes[1].imshow(pred_mask, cmap="Greens", vmin=0, vmax=1)
    axes[1].set_title("Predicted Mask")
    axes[1].axis("off")

    if gt_mask is not None:
        axes[2].imshow(gt_mask, cmap="Greens", vmin=0, vmax=1)
        axes[2].set_title("Ground Truth")
        axes[2].axis("off")

    fig.tight_layout()
    return _save(fig, save_name)


def plot_feature_importances(
    importances: Dict[str, float],
    top_n: int = 20,
    save_name: str = "feature_importances.png",
) -> str:
    """Horizontal bar chart of top-N feature importances."""
    items = sorted(importances.items(), key=lambda x: x[1], reverse=True)[:top_n]
    names, vals = zip(*items)

    fig, ax = plt.subplots(figsize=(10, max(6, top_n * 0.4)))
    bars = ax.barh(range(len(names)), vals, color=sns.color_palette("muted", len(names)))
    ax.set_yticks(range(len(names)))
    ax.set_yticklabels(names, fontsize=10)
    ax.invert_yaxis()
    ax.set_xlabel("Importance Score")
    ax.set_title(f"Top {top_n} Feature Importances")
    fig.tight_layout()
    return _save(fig, save_name)


def plot_regression_scatter(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    metric_str: str = "",
    xlabel: str = "Measured Biomass (kg)",
    ylabel: str = "Predicted Biomass (kg)",
    save_name: str = "biomass_scatter.png",
) -> str:
    """1:1 scatter plot with regression line."""
    fig, ax = plt.subplots(figsize=(7, 7))
    ax.scatter(y_true, y_pred, alpha=0.5, s=25, edgecolors="none")
    lims = [min(y_true.min(), y_pred.min()), max(y_true.max(), y_pred.max())]
    ax.plot(lims, lims, "r--", lw=1.5, label="1:1 line")
    m, b = np.polyfit(y_true, y_pred, 1)
    xs = np.linspace(*lims, 100)
    ax.plot(xs, m * xs + b, "b-", lw=1.5, alpha=0.7, label="Regression line")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.set_title(f"Predicted vs. Measured\n{metric_str}")
    ax.legend()
    ax.set_aspect("equal")
    fig.tight_layout()
    return _save(fig, save_name)


def plot_confusion_matrix(
    cm: np.ndarray,
    class_names: List[str],
    normalize: bool = True,
    save_name: str = "confusion_matrix.png",
) -> str:
    """Seaborn heatmap of confusion matrix."""
    if normalize:
        cm_plot = cm.astype(float) / (cm.sum(axis=1, keepdims=True) + 1e-8)
        fmt = ".2f"
        title = "Normalized Confusion Matrix"
    else:
        cm_plot = cm
        fmt = "d"
        title = "Confusion Matrix"

    fig, ax = plt.subplots(figsize=(6, 5))
    sns.heatmap(
        cm_plot,
        annot=True,
        fmt=fmt,
        cmap="Blues",
        xticklabels=class_names,
        yticklabels=class_names,
        ax=ax,
    )
    ax.set_xlabel("Predicted")
    ax.set_ylabel("True")
    ax.set_title(title)
    fig.tight_layout()
    return _save(fig, save_name)


def plot_carbon_map(
    carbon_grid: np.ndarray,
    title: str = "Carbon Density Map (MgC/ha)",
    save_name: str = "carbon_map.png",
    vmax: Optional[float] = None,
) -> str:
    """False-color map of carbon density."""
    fig, ax = plt.subplots(figsize=(10, 8))
    im = ax.imshow(carbon_grid, cmap="YlGn", vmin=0, vmax=vmax or carbon_grid.max())
    plt.colorbar(im, ax=ax, label="MgC/ha")
    ax.set_title(title)
    ax.axis("off")
    fig.tight_layout()
    return _save(fig, save_name)


def plot_uncertainty_violin(
    carbon_means: np.ndarray,
    carbon_lowers: np.ndarray,
    carbon_uppers: np.ndarray,
    species: List[str],
    save_name: str = "uncertainty_violin.png",
) -> str:
    """Violin plot of carbon uncertainty intervals per species."""
    import pandas as pd

    records = []
    for m, lo, hi, sp in zip(carbon_means, carbon_lowers, carbon_uppers, species):
        records.append({"species": sp, "carbon_kg": m, "ci_width_kg": hi - lo})
    df = pd.DataFrame(records)

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    sns.violinplot(data=df, x="species", y="carbon_kg", ax=axes[0])
    axes[0].set_title("Carbon Stock Distribution")
    axes[0].set_ylabel("Carbon (kg C/tree)")

    sns.violinplot(data=df, x="species", y="ci_width_kg", ax=axes[1])
    axes[1].set_title("95% CI Width")
    axes[1].set_ylabel("CI Width (kg C)")

    fig.tight_layout()
    return _save(fig, save_name)


def plot_ablation_bar(
    ablation_results: Dict[str, float],
    metric_name: str = "R²",
    save_name: str = "ablation_study.png",
) -> str:
    """Bar chart comparing ablation variants."""
    names = list(ablation_results.keys())
    vals = [ablation_results[n] for n in names]
    colors = ["#2196F3" if n == "full_model" else "#FF5722" for n in names]

    fig, ax = plt.subplots(figsize=(max(8, len(names) * 1.5), 5))
    bars = ax.bar(names, vals, color=colors)
    ax.axhline(y=vals[0] if names[0] == "full_model" else max(vals), color="blue", linestyle="--", alpha=0.5)
    ax.set_ylabel(metric_name)
    ax.set_title("Ablation Study Results")
    ax.set_xticklabels(names, rotation=30, ha="right")

    for bar, val in zip(bars, vals):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.005,
                f"{val:.3f}", ha="center", va="bottom", fontsize=9)

    patches = [
        mpatches.Patch(color="#2196F3", label="Full model"),
        mpatches.Patch(color="#FF5722", label="Ablated"),
    ]
    ax.legend(handles=patches)
    fig.tight_layout()
    return _save(fig, save_name)


def plot_training_history(
    train_losses: List[float],
    val_losses: Optional[List[float]] = None,
    metric_name: str = "Loss",
    save_name: str = "training_history.png",
) -> str:
    """Training/validation loss curves."""
    fig, ax = plt.subplots(figsize=(8, 5))
    epochs = range(1, len(train_losses) + 1)
    ax.plot(epochs, train_losses, "b-o", ms=4, label="Train")
    if val_losses:
        ax.plot(epochs, val_losses[:len(train_losses)], "r-o", ms=4, label="Validation")
    ax.set_xlabel("Epoch")
    ax.set_ylabel(metric_name)
    ax.set_title("Training History")
    ax.legend()
    fig.tight_layout()
    return _save(fig, save_name)
