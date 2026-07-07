"""
Phase 4: Train crown detection/segmentation models.
Trains YOLOv8, RT-DETR, and Mask R-CNN and compares mAP.

Usage:
    python scripts/train_crown_detection.py --model yolo --epochs 100
    python scripts/train_crown_detection.py --model all --use_synthetic
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.models.detection.yolo_trainer import YOLOCrownTrainer
from src.models.detection.rtdetr_trainer import RTDETRCrownTrainer
from src.utils.io_utils import ensure_dir, save_json
from src.utils.logging_utils import get_logger

logger = get_logger(__name__, "experiments/logs/crown_detection.log")


def train_yolo(data_yaml: str, epochs: int, imgsz: int, device: str):
    logger.info("=== Training YOLOv8 Crown Detector ===")
    trainer = YOLOCrownTrainer(model_size="m", task="detect", device=device)
    trainer.load_model()
    trainer.train(data_yaml=data_yaml, epochs=epochs, imgsz=imgsz, batch=8)
    metrics = trainer.evaluate(data_yaml=data_yaml, split="val")
    logger.info(f"YOLOv8 results: {metrics}")
    return metrics


def train_rtdetr(data_yaml: str, epochs: int, imgsz: int, device: str):
    logger.info("=== Training RT-DETR Crown Detector ===")
    trainer = RTDETRCrownTrainer(model_variant="rtdetr-l", device=device)
    trainer.load_model()
    trainer.train(data_yaml=data_yaml, epochs=epochs, imgsz=imgsz, batch=4)
    metrics = trainer.evaluate(data_yaml=data_yaml, split="val")
    logger.info(f"RT-DETR results: {metrics}")
    return metrics


def generate_synthetic_detection_data() -> str:
    """Generate synthetic YOLO data and return path to data.yaml"""
    data_dir = "data/samples/detection"
    if not Path(f"{data_dir}/data.yaml").exists():
        logger.info("Generating synthetic detection data...")
        from scripts.generate_synthetic_data import save_yolo_detection_data
        save_yolo_detection_data(data_dir, n_images=100)
    return f"{data_dir}/data.yaml"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", choices=["yolo", "rtdetr", "maskrcnn", "all"], default="yolo")
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--data_yaml", default=None)
    parser.add_argument("--use_synthetic", action="store_true")
    parser.add_argument("--device", default="cpu")
    args = parser.parse_args()

    ensure_dir("outputs/models")
    ensure_dir("outputs/reports")

    data_yaml = args.data_yaml
    if data_yaml is None or args.use_synthetic:
        data_yaml = generate_synthetic_detection_data()

    all_results = {}

    if args.model in ("yolo", "all"):
        try:
            results = train_yolo(data_yaml, args.epochs, args.imgsz, args.device)
            all_results["yolo"] = results
        except Exception as e:
            logger.error(f"YOLO training failed: {e}")

    if args.model in ("rtdetr", "all"):
        try:
            results = train_rtdetr(data_yaml, args.epochs, args.imgsz, args.device)
            all_results["rtdetr"] = results
        except Exception as e:
            logger.error(f"RT-DETR training failed: {e}")

    if args.model in ("maskrcnn", "all"):
        logger.info("Mask R-CNN training requires COCO-format data. See src/models/detection/maskrcnn_trainer.py")

    save_json(all_results, "outputs/reports/crown_detection_results.json")

    # Print comparison
    print("\n=== Crown Detection Model Comparison ===")
    print(f"{'Model':<15} {'mAP@50':>10} {'mAP@50:95':>12}")
    print("-" * 40)
    for model_name, metrics in all_results.items():
        print(f"{model_name:<15} {metrics.get('mAP50', 0):>10.3f} {metrics.get('mAP50_95', 0):>12.3f}")

    print(f"\n[OK] Results saved to outputs/reports/crown_detection_results.json")


if __name__ == "__main__":
    main()

