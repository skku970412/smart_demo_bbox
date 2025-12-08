from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


SessionStatus = Literal["starting", "running", "finished", "error"]


class SessionCreate(BaseModel):
    video_id: str
    model_name: str = "small_obj_det_v1"
    confidence_threshold: float = Field(0.3, ge=0.0, le=1.0)


class SessionInfo(BaseModel):
    session_id: str
    video_id: str
    status: SessionStatus
    model_name: str
    created_at: datetime
    current_frame: Optional[int] = None
    confidence_threshold: Optional[float] = Field(default=None, ge=0.0, le=1.0)
