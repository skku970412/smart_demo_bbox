import json
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from ..config import settings
from ..schemas.video import VideoMetadata


class VideoService:
    """Handles video discovery and lookup."""

    def __init__(self, video_dir: Path):
        self.video_dir = video_dir
        self._videos: Dict[str, VideoMetadata] = {}
        self._metadata_path = video_dir / "_metadata.json"
        self.reload()

    def reload(self) -> None:
        """Scan the video directory for media files."""
        self._videos.clear()
        meta_map = self._load_metadata()
        for path in self._iter_video_files(self.video_dir):
            video_id = path.stem
            entry = meta_map.get(video_id, {})
            metadata = VideoMetadata(
                id=video_id,
                filename=path.name,
                path=path.resolve(),
                duration_sec=entry.get("duration_sec"),
                width=entry.get("width"),
                height=entry.get("height"),
                fps=entry.get("fps"),
                frame_count=entry.get("frame_count"),
                detections_cached=entry.get("detections_cached", False),
            )
            self._videos[video_id] = metadata

    def _load_metadata(self) -> Dict[str, Dict]:
        if not self._metadata_path.exists():
            return {}
        try:
            with self._metadata_path.open("r", encoding="utf-8") as handle:
                data = json.load(handle)
                if isinstance(data, dict):
                    return data
        except Exception:
            pass
        return {}

    def _iter_video_files(self, root: Path) -> Iterable[Path]:
        if not root.exists():
            return []
        extensions = {".mp4", ".mov", ".mkv", ".avi"}
        for file in root.iterdir():
            if file.is_file() and file.suffix.lower() in extensions:
                yield file

    def list_videos(self) -> List[VideoMetadata]:
        return list(self._videos.values())

    def get_video(self, video_id: str) -> Optional[VideoMetadata]:
        return self._videos.get(video_id)


video_service = VideoService(settings.video_dir)
