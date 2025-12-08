from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    data_dir: Path = Path("data")
    video_dir: Path = Path("data/videos")
    ai_server_url: str = "http://localhost:9000"
    model_weights_path: Path = Path("model/LEAF-YOLO/cfg/LEAF-YOLO/leaf-sizes/weights/best.pt")
    model_device: str | None = None
    model_img_size: int = 640
    model_conf_threshold: float = 0.25
    model_iou_threshold: float = 0.45
    max_infer_frames: int = 300
    target_infer_fps: float = 30.0
    max_replay_loops: int = 0  # 0 = infinite loop for cached playback

    model_config = SettingsConfigDict(env_prefix="APP_", env_file=".env", extra="ignore")

    @property
    def video_dir_exists(self) -> bool:
        return self.video_dir.exists()


settings = Settings()
