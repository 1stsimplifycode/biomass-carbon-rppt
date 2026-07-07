"""
RT-DETR (Real-Time Detection Transformer) trainer for tree crown detection.
Uses Ultralytics RT-DETR implementation.
"""
from pathlib import Path
from typing import Dict, List, Optional

from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


class RTDETRCrownTrainer:
    """
    Wraps Ultralytics RT-DETR for tree crown detection.
    RT-DETR achieves transformer accuracy at YOLO speed.
    """

    def __init__(
        self,
        model_variant: str = "rtdetr-l",
        device: str = "cpu",
        output_dir: str = "outputs/models/rtdetr",
    ):
        """
        Args:
            model_variant: 'rtdetr-l' or 'rtdetr-x'
            device: inference device
        """
        self.model_variant = model_variant
        self.device = device
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.model = None

    def load_model(self, weights: Optional[str] = None) -> None:
        try:
            from ultralytics import RTDETR
        except ImportError:
            raise ImportError("Install ultralytics>=8.0: pip install ultralytics")

        model_name = weights if weights else f"{self.model_variant}.pt"
        self.model = RTDETR(model_name)
        logger.info(f"Loaded RT-DETR model: {model_name}")

    def train(
        self,
        data_yaml: str,
        epochs: int = 100,
        imgsz: int = 640,
        batch: int = 8,
        **kwargs,
    ) -> Dict:
        if self.model is None:
            self.load_model()
        results = self.model.train(
            data=data_yaml,
            epochs=epochs,
            imgsz=imgsz,
            batch=batch,
            device=self.device,
            project=str(self.output_dir),
            name="crown_rtdetr",
            **kwargs,
        )
        logger.info(f"RT-DETR training complete")
        return results

    def evaluate(self, data_yaml: str, split: str = "val") -> Dict:
        if self.model is None:
            raise RuntimeError("Model not loaded.")
        metrics = self.model.val(data=data_yaml, split=split, device=self.device)
        return {
            "mAP50": float(metrics.box.map50),
            "mAP50_95": float(metrics.box.map),
        }

    def predict(self, source: str, conf: float = 0.25) -> List:
        if self.model is None:
            raise RuntimeError("Model not loaded.")
        return self.model.predict(source=source, conf=conf, device=self.device)
