"""
Comprehensive evaluation metrics for all pipeline stages.
"""
from typing import Dict, List, Optional, Tuple

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    mean_absolute_percentage_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
)

from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


class SegmentationMetrics:
    """IoU, Dice, Precision, Recall for semantic/binary segmentation."""

    @staticmethod
    def iou(pred: np.ndarray, target: np.ndarray, threshold: float = 0.5) -> float:
        p = (pred > threshold).astype(bool)
        t = target.astype(bool)
        inter = (p & t).sum()
        union = (p | t).sum()
        return float(inter / (union + 1e-8))

    @staticmethod
    def dice(pred: np.ndarray, target: np.ndarray, threshold: float = 0.5) -> float:
        p = (pred > threshold).astype(bool)
        t = target.astype(bool)
        inter = (p & t).sum()
        return float(2 * inter / (p.sum() + t.sum() + 1e-8))

    @staticmethod
    def pixel_accuracy(pred: np.ndarray, target: np.ndarray, threshold: float = 0.5) -> float:
        p = (pred > threshold).astype(bool)
        t = target.astype(bool)
        return float((p == t).mean())

    @classmethod
    def compute_all(
        cls, pred: np.ndarray, target: np.ndarray, threshold: float = 0.5
    ) -> Dict[str, float]:
        p = (pred > threshold).astype(bool).flatten()
        t = target.astype(bool).flatten()
        tp = (p & t).sum()
        fp = (p & ~t).sum()
        fn = (~p & t).sum()
        precision = tp / (tp + fp + 1e-8)
        recall = tp / (tp + fn + 1e-8)
        return {
            "iou": cls.iou(pred, target, threshold),
            "dice": cls.dice(pred, target, threshold),
            "pixel_accuracy": cls.pixel_accuracy(pred, target, threshold),
            "precision": float(precision),
            "recall": float(recall),
            "f1": float(2 * precision * recall / (precision + recall + 1e-8)),
        }


class DetectionMetrics:
    """
    mAP computation for object detection.
    Supports AP@50 and AP@50:95.
    """

    @staticmethod
    def iou_bbox(box1: np.ndarray, box2: np.ndarray) -> float:
        """IoU between two [x1,y1,x2,y2] boxes."""
        xi1 = max(box1[0], box2[0])
        yi1 = max(box1[1], box2[1])
        xi2 = min(box1[2], box2[2])
        yi2 = min(box1[3], box2[3])
        inter = max(0, xi2 - xi1) * max(0, yi2 - yi1)
        area1 = (box1[2] - box1[0]) * (box1[3] - box1[1])
        area2 = (box2[2] - box2[0]) * (box2[3] - box2[1])
        return inter / (area1 + area2 - inter + 1e-8)

    @classmethod
    def average_precision(
        cls,
        pred_boxes: List[np.ndarray],
        pred_scores: List[np.ndarray],
        gt_boxes: List[np.ndarray],
        iou_threshold: float = 0.5,
    ) -> float:
        """Compute AP for a single IoU threshold over all images."""
        all_dets = []
        for img_id, (boxes, scores) in enumerate(zip(pred_boxes, pred_scores)):
            for box, score in zip(boxes, scores):
                all_dets.append((score, img_id, box))

        all_dets.sort(key=lambda x: -x[0])
        n_gt = sum(len(g) for g in gt_boxes)
        matched = [{} for _ in gt_boxes]

        tp_list, fp_list = [], []
        for score, img_id, pred_box in all_dets:
            gt = gt_boxes[img_id]
            best_iou, best_j = 0.0, -1
            for j, gt_box in enumerate(gt):
                iou = cls.iou_bbox(pred_box, gt_box)
                if iou > best_iou:
                    best_iou, best_j = iou, j
            if best_iou >= iou_threshold and best_j not in matched[img_id]:
                tp_list.append(1)
                fp_list.append(0)
                matched[img_id][best_j] = True
            else:
                tp_list.append(0)
                fp_list.append(1)

        tp_cum = np.cumsum(tp_list)
        fp_cum = np.cumsum(fp_list)
        precision = tp_cum / (tp_cum + fp_cum + 1e-8)
        recall = tp_cum / (n_gt + 1e-8)

        # 11-point interpolation
        ap = 0.0
        for t in np.arange(0, 1.1, 0.1):
            p_at_r = precision[recall >= t].max() if (recall >= t).any() else 0.0
            ap += p_at_r / 11.0
        return ap

    @classmethod
    def map_at_thresholds(
        cls,
        pred_boxes, pred_scores, gt_boxes,
        thresholds=None,
    ) -> Dict[str, float]:
        if thresholds is None:
            thresholds = np.arange(0.50, 1.00, 0.05)
        aps = [cls.average_precision(pred_boxes, pred_scores, gt_boxes, t) for t in thresholds]
        return {
            "mAP50": aps[0],
            "mAP50_95": float(np.mean(aps)),
        }


class ClassificationMetrics:
    """F1, accuracy, per-class metrics, confusion matrix."""

    @staticmethod
    def compute_all(
        y_true: np.ndarray,
        y_pred: np.ndarray,
        class_names: Optional[List[str]] = None,
    ) -> Dict:
        cm = confusion_matrix(y_true, y_pred)
        report = classification_report(
            y_true, y_pred, target_names=class_names, output_dict=True, zero_division=0
        )
        return {
            "accuracy": accuracy_score(y_true, y_pred),
            "f1_macro": f1_score(y_true, y_pred, average="macro", zero_division=0),
            "f1_weighted": f1_score(y_true, y_pred, average="weighted", zero_division=0),
            "precision_macro": precision_score(y_true, y_pred, average="macro", zero_division=0),
            "recall_macro": recall_score(y_true, y_pred, average="macro", zero_division=0),
            "confusion_matrix": cm.tolist(),
            "per_class_report": report,
        }


class RegressionMetrics:
    """RMSE, MAE, R², MAPE, bias for biomass regression."""

    @staticmethod
    def compute_all(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
        y_true = np.asarray(y_true)
        y_pred = np.asarray(y_pred)
        rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
        mae = float(mean_absolute_error(y_true, y_pred))
        r2 = float(r2_score(y_true, y_pred))
        try:
            mape = float(mean_absolute_percentage_error(y_true, y_pred)) * 100
        except Exception:
            mape = float(np.mean(np.abs((y_true - y_pred) / (y_true + 1e-8))) * 100)
        bias = float(np.mean(y_pred - y_true))
        bias_pct = float(bias / (np.mean(y_true) + 1e-8) * 100)
        return {
            "rmse": rmse,
            "mae": mae,
            "r2": r2,
            "mape_pct": mape,
            "bias": bias,
            "bias_pct": bias_pct,
            "rmse_pct": rmse / (np.mean(y_true) + 1e-8) * 100,
        }
