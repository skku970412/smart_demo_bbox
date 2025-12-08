from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Iterable, Tuple

from backend.app.config import settings


def probe_dimensions(src: Path) -> Tuple[int, int]:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=width,height",
        "-of",
        "json",
        str(src),
    ]
    result = subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    data = json.loads(result.stdout.decode("utf-8"))
    streams = data.get("streams", [])
    if not streams:
        return 0, 0
    width = int(streams[0].get("width") or 0)
    height = int(streams[0].get("height") or 0)
    return width, height


def run_ffmpeg_scale(src: Path, dst: Path, max_dim: int) -> bool:
    scale_filter = f"scale='if(gt(iw,ih),{max_dim},-2)':'if(gt(iw,ih),-2,{max_dim})':flags=lanczos"
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(src),
        "-vf",
        scale_filter,
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "20",
        "-movflags",
        "+faststart",
        "-an",
        str(dst),
    ]
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return True
    except FileNotFoundError:
        raise RuntimeError("ffmpeg 명령을 찾을 수 없습니다. 시스템에 ffmpeg를 설치해 주세요.")
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(f"ffmpeg 실패: {exc.stderr.decode('utf-8', errors='ignore')}" )


def downscale_video(path: Path, max_dim: int) -> bool:
    try:
        width, height = probe_dimensions(path)
    except Exception as exc:
        print(f"[warn] {path.name} 메타데이터 확인 실패: {exc}")
        return False

    if width <= max_dim and height <= max_dim:
        print(f"[skip] {path.name} ({width}x{height}) 이미 {max_dim}px 이하")
        return False

    tmp_dir = Path(tempfile.mkdtemp(prefix="downscale_"))
    tmp_path = tmp_dir / path.name
    try:
        run_ffmpeg_scale(path, tmp_path, max_dim=max_dim)
    except Exception as exc:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        print(f"[warn] {path.name} 변환 실패: {exc}")
        return False

    backup_path = path.with_suffix(path.suffix + ".bak")
    if backup_path.exists():
        backup_path.unlink()
    path.rename(backup_path)
    shutil.move(str(tmp_path), str(path))
    shutil.rmtree(tmp_dir, ignore_errors=True)
    print(f"[done] {path.name}: {width}x{height} -> max {max_dim}px (backup: {backup_path.name})")
    return True


def main(video_ids: Iterable[str], max_dim: int) -> None:
    video_dir = settings.video_dir
    targets = []
    for video_file in video_dir.glob("*.mp4"):
        if video_ids and video_file.stem not in video_ids:
            continue
        targets.append(video_file)

    if not targets:
        print("[info] 대상 영상이 없습니다.")
        return

    for video_path in targets:
        downscale_video(video_path, max_dim=max_dim)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="mp4 긴 변을 지정한 픽셀 이하로 리사이즈합니다 (libx264 인코딩).")
    parser.add_argument("--video-id", action="append", help="특정 영상 ID만 처리 (반복 가능)")
    parser.add_argument("--max-dim", type=int, default=640, help="긴 변 최대 픽셀 (기본 640)")
    args = parser.parse_args()
    ids = args.video_id or []
    main(ids, max_dim=args.max_dim)
