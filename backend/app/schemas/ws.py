from typing import List

from pydantic import BaseModel


class BoundingBox(BaseModel):
    x_min: float
    y_min: float
    x_max: float
    y_max: float


class Detection(BaseModel):
    id: str
    class_id: int
    class_name: str
    score: float
    bbox: BoundingBox


class InferenceFrame(BaseModel):
    session_id: str
    frame_index: int
    timestamp_ms: int
    fps_infer: float
    video_time_sec: float
    detections: List[Detection]
