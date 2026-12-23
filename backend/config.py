"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """GridSense AI backend settings."""

    firebase_project_id: str = "gridsense-ai-16dcc"
    firebase_storage_bucket: str = "gridsense-ai-16dcc.firebasestorage.app"
    google_application_credentials: str = ""
    cors_origins: str = (
        "http://localhost:5000,http://127.0.0.1:5000,"
        "http://localhost:5500,http://127.0.0.1:5500,"
        "http://localhost:8080,http://127.0.0.1:8080,"
        "https://gridsense-ai-16dcc.web.app,https://gridsense-ai-16dcc.firebaseapp.com"
    )
    demo_building_id: str = "gridsense-demo-building"
    api_prefix: str = "/api"

    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
