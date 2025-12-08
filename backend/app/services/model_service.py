from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import List, Tuple

import cv2
import numpy as np
import torch

from backend.app.config import settings
from backend.app.routes.models import DEFAULT_CLASSES
from backend.app.schemas.ws import BoundingBox, Detection

LEAF_ROOT = Path(__file__).resolve().parents[3] / "model" / "LEAF-YOLO"
if LEAF_ROOT.exists() and str(LEAF_ROOT) not in sys.path:
    sys.path.append(str(LEAF_ROOT))

try:
    from utils.datasets import letterbox
    from utils.general import check_img_size, non_max_suppression, scale_coords
    from utils.torch_utils import select_device
except Exception:  # pragma: no cover - defensive import guard
    letterbox = None  # type: ignore
    check_img_size = None  # type: ignore
    non_max_suppression = None  # type: ignore
    scale_coords = None  # type: ignore
    select_device = None  # type: ignore


class LeafYoloService:
    """Thin wrapper around LEAF-YOLO weights for frame-level inference."""

    def __init__(
        self,
        weights_path: Path,
        device_preference: str | None = None,
        img_size: int = 640,
        conf_thres: float = 0.25,
        iou_thres: float = 0.45,
    ) -> None:
        self.available = False
        self.conf_thres = conf_thres
        self.iou_thres = iou_thres
        self.weights_path = weights_path

        if not weights_path.exists() or not all(
            [letterbox, check_img_size, non_max_suppression, scale_coords, select_device]
        ):
            return

        try:
            self.device = select_device(device_preference or ("0" if torch.cuda.is_available() else "cpu"))
            ckpt = torch.load(weights_path, map_location=self.device)
            raw_model = ckpt["ema"] if ckpt.get("ema") is not None else ckpt["model"]
            self.model = raw_model.float()
            if hasattr(self.model, "fuse"):
                self.model = self.model.fuse()
            self.model.eval()
            self.model.to(self.device)
            self.names = self._load_names()
            self.stride = int(getattr(self.model, "stride", [32])[0]) if hasattr(self.model, "stride") else 32
            self.img_size = check_img_size(img_size, s=self.stride)
            self.half = self.device.type != "cpu"
            if self.half:
                self.model.half()
            self.available = True
        except Exception:
            self.available = False

    def _load_names(self) -> List[str]:
        if not hasattr(self, "model"):
            return [c.name for c in DEFAULT_CLASSES]
        names = getattr(self.model, "names", None)
        if hasattr(self.model, "module") and hasattr(self.model.module, "names"):
            names = self.model.module.names
        if names:
            return [str(n) for n in names]
        return [c.name for c in DEFAULT_CLASSES]

    def _preprocess(self, frame: np.ndarray) -> np.ndarray:
        # letterbox returns (img, ratio, pad)
        img = letterbox(frame, new_shape=self.img_size, stride=self.stride, auto=False)[0]
        img = img[:, :, ::-1].transpose(2, 0, 1)  # BGR to RGB, HWC to CHW
        return np.ascontiguousarray(img)

    def predict(self, frame: np.ndarray, conf_override: float | None = None) -> Tuple[List[Detection], float]:
        """Run inference on a single BGR frame. Returns detections and fps_infer."""
        if not self.available:
            return [], 0.0

        img = self._preprocess(frame)
        img_t = torch.from_numpy(img).to(self.device)
        img_t = img_t.half() if self.half else img_t.float()
        img_t /= 255.0
        if img_t.ndimension() == 3:
            img_t = img_t.unsqueeze(0)

        t0 = time.perf_counter()
        with torch.no_grad():
            pred = self.model(img_t, augment=False)[0]
        conf = conf_override if conf_override is not None else self.conf_thres
        pred = non_max_suppression(pred, conf, self.iou_thres, classes=None, agnostic=False)[0]

        if self.device.type != "cpu":
            torch.cuda.synchronize(self.device)
        infer_time = time.perf_counter() - t0
        fps_infer = 1.0 / infer_time if infer_time > 0 else 0.0

        detections: List[Detection] = []
        if pred is not None and len(pred):
            pred[:, :4] = scale_coords(img_t.shape[2:], pred[:, :4], frame.shape).round()
            height, width = frame.shape[:2]
            for *xyxy, score, cls_id in pred.tolist():
                x1, y1, x2, y2 = xyxy
                detections.append(
                    Detection(
                        id="",
                        class_id=int(cls_id),
                        class_name=self._class_name(int(cls_id)),
                        score=float(score),
                        bbox=BoundingBox(
                            x_min=max(0.0, x1 / width),
                            y_min=max(0.0, y1 / height),
                            x_max=min(1.0, x2 / width),
                            y_max=min(1.0, y2 / height),
                        ),
                    )
                )
        return detections, fps_infer

    def _class_name(self, idx: int) -> str:
        if 0 <= idx < len(self.names):
            return self.names[idx]
        if 0 <= idx < len(DEFAULT_CLASSES):
            return DEFAULT_CLASSES[idx].name
        return f"class_{idx}"


leaf_model = LeafYoloService(
    weights_path=settings.model_weights_path,
    device_preference=settings.model_device,
    img_size=settings.model_img_size,
    conf_thres=settings.model_conf_threshold,
    iou_thres=settings.model_iou_threshold,
)
