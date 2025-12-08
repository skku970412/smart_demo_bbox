from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..config import settings


class PrecomputedStore:
    """Load/save per-video detection frames."""

    def __init__(self, root: Path):
        self.root = root

    def path(self, video_id: str) -> Path:
        return self.root / f"{video_id}.detections.json"

    def has(self, video_id: str) -> bool:
        return self.path(video_id).exists()

    def load(self, video_id: str) -> Optional[List[Dict[str, Any]]]:
        path = self.path(video_id)
        if not path.exists():
            return None
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)

    def save(self, video_id: str, frames: List[Dict[str, Any]]) -> Path:
        path = self.path(video_id)
        self.root.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as handle:
            json.dump(frames, handle, ensure_ascii=False)
        return path


precomputed_store = PrecomputedStore(settings.video_dir)
