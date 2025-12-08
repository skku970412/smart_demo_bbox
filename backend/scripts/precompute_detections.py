from __future__ import annotations

import argparse
import time
from typing import Iterable, List

import cv2

from backend.app.config import settings
from backend.app.schemas.ws import Detection, InferenceFrame
from backend.app.services.model_service import leaf_model
from backend.app.services.precomputed_service import precomputed_store
from backend.app.services.video_service import video_service


def iter_frames(video_path: str, limit: int | None = None):
    cap = cv2.VideoCapture(video_path)
    try:
        fps_video = cap.get(cv2.CAP_PROP_FPS) or 30.0
        frame_idx = 0
        while True:
            if limit and frame_idx >= limit:
                break
            ret, frame = cap.read()
            if not ret:
                break
            frame_idx += 1
            yield frame_idx, frame, fps_video
    finally:
        cap.release()


def build_frame_payload(
    frame_idx: int, fps_video: float, detections: List[Detection], fps_infer: float
) -> dict:
    return {
        "frame_index": frame_idx,
        "timestamp_ms": int(frame_idx / fps_video * 1000),
        "fps_infer": float(fps_infer),
        "video_time_sec": frame_idx / fps_video,
        "detections": [det.model_dump() for det in detections],
    }


def process_video(video_id: str, overwrite: bool = False, limit_frames: int | None = None) -> None:
    video = video_service.get_video(video_id)
    if not video:
        print(f"[skip] video '{video_id}' not found")
        return
    if precomputed_store.has(video_id) and not overwrite:
        print(f"[skip] {video_id} already has precomputed detections")
        return
    if not leaf_model.available:
        raise RuntimeError("Model not available. Check weights/device configuration.")

    frames_out: List[dict] = []
    if limit_frames is None:
        limit_frames = settings.max_infer_frames if settings.max_infer_frames > 0 else None

    start = time.perf_counter()
    for frame_idx, frame, fps_video in iter_frames(str(video.path), limit=limit_frames):
        detections, fps_infer = leaf_model.predict(frame)
        frames_out.append(build_frame_payload(frame_idx, fps_video, detections, fps_infer))

    path = precomputed_store.save(video_id, frames_out)
    elapsed = time.perf_counter() - start
    print(f"[done] {video_id}: {len(frames_out)} frames saved to {path} ({elapsed:.1f}s)")


def main(video_ids: Iterable[str], overwrite: bool = False, limit_frames: int | None = None):
    targets = list(video_ids) or [video.id for video in video_service.list_videos()]
    for vid in targets:
        process_video(vid, overwrite=overwrite, limit_frames=limit_frames)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Precompute detections for local videos.")
    parser.add_argument("--video-id", action="append", help="Video ID to process (repeatable).")
    parser.add_argument("--overwrite", action="store_true", help="Regenerate even if file exists.")
    parser.add_argument(
        "--max-frames",
        type=int,
        help="Limit number of frames per video (overrides APP_MAX_INFER_FRAMES for this script).",
    )
    args = parser.parse_args()
    video_ids = args.video_id or []
    main(video_ids, overwrite=args.overwrite, limit_frames=args.max_frames)
