from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
STORAGE_DIR = BASE_DIR / "storage"


class Settings(BaseSettings):
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    confidence_threshold: int = 85
    clip_threshold: float = 0.72
    enable_clip: bool = False
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    max_image_bytes: int = 5 * 1024 * 1024
    max_pdf_bytes: int = 15 * 1024 * 1024
    max_files_per_request: int = 6

    chroma_dir: Path = STORAGE_DIR / "chroma_db"
    sqlite_path: Path = STORAGE_DIR / "fixgen.db"
    manuals_dir: Path = STORAGE_DIR / "uploads" / "manuals"
    bills_dir: Path = STORAGE_DIR / "uploads" / "bills"
    temp_sessions_dir: Path = STORAGE_DIR / "uploads" / "temp_sessions"

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
