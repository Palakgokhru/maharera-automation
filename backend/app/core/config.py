"""Centralized application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(PROJECT_ROOT / ".env"), str(PROJECT_ROOT / "backend" / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "MahaRERA Automation Bot Agent"
    app_env: str = "development"
    log_level: str = "INFO"

    database_url: str = (
        "postgresql+psycopg://maharera_user:maharera_local_dev@localhost:5432/maharera_db"
    )
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    storage_dir: str = str(PROJECT_ROOT / "storage")

    maharera_base_url: str = "https://www.maharera.maharashtra.gov.in"
    maharera_it_base_url: str = "https://maharerait.maharashtra.gov.in"
    playwright_headless: bool = True
    playwright_timeout_ms: int = 45000
    playwright_nav_timeout_ms: int = 60000
    max_result_pages: int = 3
    verification_timeout_seconds: int = 300
    http_download_timeout_seconds: float = 30.0
    max_document_size_bytes: int = 50 * 1024 * 1024  # 50 MB safety cap

    @field_validator("storage_dir", mode="before")
    @classmethod
    def resolve_storage_dir(cls, value: str) -> str:
        path = Path(value)
        if not path.is_absolute():
            return str((PROJECT_ROOT / "backend" / path).resolve())
        return str(path.resolve())

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def documents_dir(self) -> Path:
        path = Path(self.storage_dir) / "documents"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def verification_dir(self) -> Path:
        path = Path(self.storage_dir) / "verification"
        path.mkdir(parents=True, exist_ok=True)
        return path


@lru_cache
def get_settings() -> Settings:
    return Settings()
