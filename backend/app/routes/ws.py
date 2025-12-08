import asyncio
import random
import time
from datetime import datetime
from typing import List

import cv2
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from ..config import settings
from ..schemas.ws import BoundingBox, Detection, InferenceFrame
from ..services.model_service import leaf_model
from ..services.precomputed_service import precomputed_store
from ..services.session_service import session_service
from ..services.video_service import video_service

router = APIRouter()


@router.websocket("/ws/inference/{session_id}")
async def inference_stream(websocket: WebSocket, session_id: str):
    """Inference stream that runs LEAF-YOLO on video frames (fallback: random demo boxes)."""
    session = session_service.get_session(session_id)
    if not session:
        await websocket.close(code=4404)
        return

    await websocket.accept()
    session_service.mark_running(session_id)
    video = video_service.get_video(session.video_id)

    if not video or not video.path.exists():
        await websocket.close(code=4404)
        return

    async def send_payload(frame_idx: int, detections: List[Detection], fps_infer: float, video_time_sec: float):
        payload = InferenceFrame(
            session_id=session_id,
            frame_index=frame_idx,
            timestamp_ms=int(time.time() * 1000),
            fps_infer=round(fps_infer, 2),
            video_time_sec=round(video_time_sec, 2),
            detections=detections,
        )
        await websocket.send_json(payload.model_dump())

    max_frames = max(1, settings.max_infer_frames)
    target_delay = 1.0 / settings.target_infer_fps if settings.target_infer_fps > 0 else 0.0
    fps_hint = getattr(video, "fps", None) or 0.0
    video_delay = 1.0 / fps_hint if fps_hint > 0 else target_delay if target_delay > 0 else 0.0

    try:
        precomputed_frames = precomputed_store.load(video.id)
        if precomputed_frames:
            loop_limit = settings.max_replay_loops if settings.max_replay_loops > 0 else None
            loop_count = 0
            while True:
                loop_count += 1
                prev_time = None
                for raw in precomputed_frames[:max_frames]:
                    detections = [Detection(**det) for det in raw.get("detections", [])]
                    inference = InferenceFrame(
                        session_id=session_id,
                        frame_index=raw.get("frame_index", 0),
                        timestamp_ms=int(time.time() * 1000),
                        fps_infer=float(raw.get("fps_infer", 0.0)),
                        video_time_sec=float(raw.get("video_time_sec", 0.0)),
                        detections=detections,
                    )
                    await websocket.send_json(inference.model_dump())
                    frame_time = inference.video_time_sec
                    interval = (frame_time - prev_time) if prev_time is not None else 0.0
                    sleep_time = interval if interval > 0 else video_delay
                    prev_time = frame_time
                    if sleep_time > 0:
                        await asyncio.sleep(sleep_time)
                if loop_limit and loop_count >= loop_limit:
                    break
            session_service.finish_session(session_id)
            await websocket.close()
            return

        if not leaf_model.available:
            delay = video_delay if video_delay > 0 else 0.25
            for frame_idx in range(1, 61):
                detections = []
                for i in range(random.randint(1, 4)):
                    x_min = round(random.uniform(0.05, 0.75), 2)
                    y_min = round(random.uniform(0.05, 0.75), 2)
                    x_max = round(min(0.98, x_min + random.uniform(0.1, 0.3)), 2)
                    y_max = round(min(0.98, y_min + random.uniform(0.1, 0.3)), 2)
                    detections.append(
                        Detection(
                            id=f"obj_{frame_idx}_{i}",
                            class_id=random.choice([0, 1, 2]),
                            class_name=random.choice(["pedestrian", "car", "truck"]),
                            score=round(random.uniform(0.4, 0.99), 2),
                            bbox=BoundingBox(x_min=x_min, y_min=y_min, x_max=x_max, y_max=y_max),
                        )
                    )
                await send_payload(
                    frame_idx=frame_idx,
                    detections=detections,
                    fps_infer=round(random.uniform(20.0, 32.0), 1),
                    video_time_sec=frame_idx * 0.033,
                )
                await asyncio.sleep(delay)
            session_service.finish_session(session_id)
            await websocket.close()
            return

        cap = cv2.VideoCapture(str(video.path))
        fps_video = cap.get(cv2.CAP_PROP_FPS) or 30.0
        frame_idx = 0

        break_loop = False
        while frame_idx < max_frames:
            ret, frame = cap.read()
            if not ret:
                break
            frame_idx += 1
            detections, fps_infer = await asyncio.to_thread(
                leaf_model.predict, frame, session.confidence_threshold if hasattr(session, "confidence_threshold") else None
            )
            for det_idx, det in enumerate(detections):
                det.id = f"det_{frame_idx}_{det_idx}"
            current_frame_idx = frame_idx
            await send_payload(
                frame_idx=frame_idx,
                detections=detections,
                fps_infer=fps_infer,
                video_time_sec=current_frame_idx / fps_video,
            )
            infer_time = (1.0 / fps_infer) if fps_infer > 0 else 0.0
            frame_period = target_delay if target_delay > 0 else 0.0
            effective_period = max(frame_period, infer_time)
            frames_to_skip = 0
            if effective_period > 0 and fps_video > 0:
                expected_frames = int(round(effective_period * fps_video))
                frames_to_skip = max(0, expected_frames - 1)

            skipped = 0
            while skipped < frames_to_skip and frame_idx < max_frames:
                if not cap.grab():
                    break_loop = True
                    break
                skipped += 1
            frame_idx += skipped

            sleep_needed = frame_period - infer_time
            if frame_period > 0 and sleep_needed > 0:
                await asyncio.sleep(sleep_needed)

            if break_loop:
                break

        session_service.finish_session(session_id)
        await websocket.close()
    except WebSocketDisconnect:
        session_service.finish_session(session_id)
    finally:
        try:
            if "cap" in locals():
                cap.release()
        except Exception:
            pass
