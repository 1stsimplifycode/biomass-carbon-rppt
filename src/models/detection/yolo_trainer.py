"""
YOLOv8 trainer wrapper for individual tree crown detection and instance segmentation.
"""
from pathlib import Path
from typing import Dict, List, Optional

from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


class YOLOCrownTrainer:
    """
    Wraps Ultralytics YOLOv8 for tree crown detection.
    Supports both bounding-box (detect) and instance segmentation (segment) modes.
    """

    def __init__(
        self,
        model_size: str = "m",
        task: str = "detect",
        device: str = "cpu",
        output_dir: str = "outputs/models/yolo",
    ):
        """
        Args:
            model_size: 'n', 's', 'm', 'l', 'x'  (nano → xlarge)
            task: 'detect' or 'segment'
            device: 'cpu', '0', '0,1', etc.
            output_dir: where to save checkpoints
        """
        self.model_size = model_size
        self.task = task
        self.device = device
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.model = None

    def _get_model_name(self) -> str:
        suffix = "-seg" if self.task == "segment" else ""
        return f"yolov8{self.model_size}{suffix}.pt"

    def load_model(self, weights: Optional[str] = None) -> None:
        try:
            from ultralytics import YOLO
        except ImportError:
            raise ImportError("Install ultralytics: pip install ultralytics")

        model_name = weights if weights else self._get_model_name()
        self.model = YOLO(model_name)
        logger.info(f"Loaded YOLO model: {model_name}")

    def train(
        self,
        data_yaml: str,
        epochs: int = 100,
        imgsz: int = 640,
        batch: int = 16,
        lr0: float = 0.01,
        patience: int = 20,
        **kwargs,
    ) -> Dict:
        """
        Train YOLOv8 on a dataset defined by data_yaml.
        Returns results dict.
        """
        if self.model is None:
            self.load_model()

        results = self.model.train(
            data=data_yaml,
            epochs=epochs,
            imgsz=imgsz,
            batch=batch,
            lr0=lr0,
            patience=patience,
            device=self.device,
            project=str(self.output_dir),
            name="crown_yolo",
            save=True,
            plots=True,
            **kwargs,
        )
        logger.info(f"YOLO training complete. Results: {results}")
        return results

    def evaluate(self, data_yaml: str, split: str = "val") -> Dict:
        """Run validation and return metrics (mAP@50, mAP@50:95)."""
        if self.model is None:
            raise RuntimeError("Model not loaded. Call load_model() first.")
        metrics = self.model.val(data=data_yaml, split=split, device=self.device)
        return {
            "mAP50": float(metrics.box.map50),
            "mAP50_95": float(metrics.box.map),
        }

    def predict(
        self,
        source: str,
        conf: float = 0.25,
        iou: float = 0.45,
        save: bool = True,
    ) -> List:
        """Run inference and return results."""
        if self.model is None:
            raise RuntimeError("Model not loaded.")
        results = self.model.predict(
            source=source,
            conf=conf,
            iou=iou,
            device=self.device,
            save=save,
            project=str(self.output_dir),
            name="predict",
        )
        return results

    def export(self, format: str = "onnx") -> str:
        """Export model to ONNX, TensorRT, etc."""
        if self.model is None:
            raise RuntimeError("Model not loaded.")
        path = self.model.export(format=format)
        logger.info(f"Model exported to {path}")
        return path

    @staticmethod
    def create_data_yaml(
        train_dir: str,
        val_dir: str,
        test_dir: str,
        output_path: str = "configs/crown_data.yaml",
        class_names: List[str] = None,
    ) -> str:
        """Generate a YOLO data.yaml file from directory paths."""
        import yaml

        if class_names is None:
            class_names = ["crown"]

        data = {
            "path": str(Path(train_dir).parent.parent),
            "train": train_dir,
            "val": val_dir,
            "test": test_dir,
            "nc": len(class_names),
            "names": class_names,
        }
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w") as f:
            yaml.dump(data, f, default_flow_style=False)
        logger.info(f"Data YAML written to {output_path}")
        return output_path
