from __future__ import annotations

import argparse
import json
from datetime import datetime
from typing import Dict, Iterable, Tuple

import cv2

from backend.app.config import settings
from backend.app.services.precomputed_service import precomputed_store
from backend.app.services.video_service import video_service
from backend.scripts.precompute_detections import process_video

METADATA_FILE = settings.video_dir / "_metadata.json"


def load_metadata() -> Dict[str, Dict]:
    if not METADATA_FILE.exists():
        return {}
    with METADATA_FILE.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def save_metadata(data: Dict[str, Dict]) -> None:
    METADATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    with METADATA_FILE.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)


def compute_video_metadata(video_path: str) -> Tuple[Dict, Dict[str, float]]:
    cap = cv2.VideoCapture(video_path)
    width = height = fps = frame_count = None
    try:
        if cap.isOpened():
            width_val = cap.get(cv2.CAP_PROP_FRAME_WIDTH)
            height_val = cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
            fps_val = cap.get(cv2.CAP_PROP_FPS)
            frame_val = cap.get(cv2.CAP_PROP_FRAME_COUNT)
            width = int(width_val) if width_val and width_val > 0 else None
            height = int(height_val) if height_val and height_val > 0 else None
            fps = float(fps_val) if fps_val and fps_val > 0 else None
            frame_count = int(frame_val) if frame_val and frame_val > 0 else None
    finally:
        cap.release()

    duration_sec = None
    if fps and frame_count:
        duration_sec = frame_count / fps if fps > 0 else None

    return {
        "width": width,
        "height": height,
        "fps": fps,
        "frame_count": frame_count,
        "duration_sec": duration_sec,
    }


def ensure_metadata(video, metadata_map: Dict[str, Dict]) -> Tuple[bool, Dict]:
    file_mtime = video.path.stat().st_mtime
    entry = metadata_map.get(video.id)
    needs_update = not entry or abs(entry.get("file_mtime", 0) - file_mtime) > 1e-6
    if not needs_update:
        return False, entry

    basic = compute_video_metadata(str(video.path))
    entry = {
        "id": video.id,
        "filename": video.filename,
        "file_mtime": file_mtime,
        "updated_at": datetime.utcnow().isoformat(),
        **basic,
    }
    metadata_map[video.id] = entry
    return True, entry


def maybe_precompute(video_id: str, limit_frames: int | None, force: bool) -> bool:
    if not force and precomputed_store.has(video_id):
        return False
    try:
        process_video(video_id, overwrite=True, limit_frames=limit_frames)
        return True
    except Exception as exc:  # pragma: no cover - script mode
        print(f"[warn] failed to precompute {video_id}: {exc}")
        return False


def main(video_ids: Iterable[str], max_frames: int | None, skip_detections: bool) -> None:
    video_service.reload()
    metadata_map = load_metadata()
    videos = video_service.list_videos()
    processed_ids = set()
    metadata_changed = False

    for video in videos:
        if video_ids and video.id not in video_ids:
            continue
        processed_ids.add(video.id)
        updated, entry = ensure_metadata(video, metadata_map)
        metadata_changed = metadata_changed or updated
        detection_ready = precomputed_store.has(video.id)
        if not skip_detections and (updated or not detection_ready):
            ran = maybe_precompute(video.id, limit_frames=max_frames, force=True)
            detection_ready = detection_ready or ran
        entry = metadata_map[video.id]
        if entry.get("detections_cached") != detection_ready:
            entry["detections_cached"] = detection_ready
            metadata_changed = True

    if not video_ids:
        stale_ids = set(metadata_map.keys()) - {v.id for v in videos}
        if stale_ids:
            for stale in stale_ids:
                metadata_map.pop(stale, None)
            metadata_changed = True

    if metadata_changed:
        save_metadata(metadata_map)
        print(f"[meta] metadata saved to {METADATA_FILE}")
    else:
        print("[meta] metadata already up-to-date")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Prepare video metadata and cached detections.")
    parser.add_argument("--video-id", action="append", help="Video ID to limit processing (repeatable).")
    parser.add_argument("--max-frames", type=int, help="Override number of frames for detection precompute.")
    parser.add_argument("--skip-detections", action="store_true", help="Only compute metadata (skip detection cache).")
    args = parser.parse_args()
    ids = args.video_id or []
    main(ids, max_frames=args.max_frames, skip_detections=args.skip_detections)
