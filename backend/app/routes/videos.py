from pathlib import Path
from typing import List

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from ..services.video_service import video_service
from ..schemas.video import VideoMetadata

router = APIRouter(prefix="/api/videos", tags=["videos"])


@router.get("", response_model=List[VideoMetadata])
def list_videos() -> List[VideoMetadata]:
    """Return available videos from the data directory."""
    return video_service.list_videos()


@router.get("/{video_id}", include_in_schema=False)
def stream_video(video_id: str):
    """Serve the raw video file for HTML5 playback."""
    video = video_service.get_video(video_id)
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    return FileResponse(path=video.path, filename=video.filename, media_type="video/mp4")
