from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field


class VideoMetadata(BaseModel):
    id: str
    filename: str
    path: Path
    duration_sec: Optional[float] = None
    width: Optional[int] = None
    height: Optional[int] = None
    fps: Optional[float] = None
    frame_count: Optional[int] = None
    detections_cached: bool = False

    model_config = {
        "json_encoders": {Path: lambda p: str(p)},
    }
