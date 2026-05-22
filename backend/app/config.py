from __future__ import annotations
from functools import lru_cache
from typing import List
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

WEAK_SECRET_KEYS = {
    "change-me-in-production",
    "secret",
    "changeme",
    "password",
    "supersecret",
}


class Settings(BaseSettings):
    APP_NAME: str = "InvestigateIQ AI"
    DEBUG: bool = False
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # Stored as `str` here; comma-split via the `allowed_origins` property below.
    # Reason: pydantic-settings tries to JSON-parse env values typed as `List[str]`,
    # which makes `ALLOWED_ORIGINS=http://a,http://b` fail at boot.
    ALLOWED_ORIGINS: str = "http://localhost:5023,http://localhost:5173"
    RATE_LIMIT_PER_MINUTE: int = 60

    @property
    def allowed_origins(self) -> List[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]

    DATABASE_URL: str = "sqlite+aiosqlite:///./investigateiq.db"
    TEST_DATABASE_URL: str = "sqlite+aiosqlite:///:memory:"

    # Filesystem path for uploaded evidence blobs. Swap to S3/Azure-Blob in prod.
    STORAGE_ROOT: str = "./var/storage"

    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4.1-mini-2025-04-14"

    # DeepInfra Whisper Large v3 — matches portfolio PDF spec
    DEEPINFRA_API_KEY: str = ""
    DEEPINFRA_BASE_URL: str = "https://api.deepinfra.com/v1/openai"
    WHISPER_MODEL: str = "openai/whisper-large-v3"
    MOCK_WHISPER: bool = False

    # Optional Azure Document Intelligence (Form Recognizer) — used by an external
    # OCR worker. Endpoints are kept for forward compatibility; current code path
    # accepts pre-OCR'd documents (set `ocr_text` directly).
    AZURE_DI_ENDPOINT: str = ""
    AZURE_DI_KEY: str = ""

    @field_validator("SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, v: str) -> str:
        if len(v) < 32:
            raise ValueError("SECRET_KEY must be at least 32 characters long")
        if v.lower() in WEAK_SECRET_KEYS:
            raise ValueError("SECRET_KEY is too weak — use a securely generated value")
        return v

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
