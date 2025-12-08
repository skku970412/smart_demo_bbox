from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from backend.app.config import settings
from backend.app.routes import models, sessions, videos, ws
from backend.app.services.video_service import video_service

app = FastAPI(title="Small Object Detection Backend", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(models.router)
app.include_router(videos.router)
app.include_router(sessions.router)
app.include_router(ws.router)


@app.get("/videos/{video_id}", include_in_schema=False)
def stream_video_public(video_id: str):
    """Public video endpoint for HTML5 <video> tags."""
    video = video_service.get_video(video_id)
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    return FileResponse(path=video.path, filename=video.filename, media_type="video/mp4")


@app.get("/health")
def healthcheck():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
