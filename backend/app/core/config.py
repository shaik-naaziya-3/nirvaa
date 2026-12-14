from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR.parent / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "NIRVAA"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'nirvaa.db').as_posix()}"

    JWT_SECRET_KEY: str = "dev-insecure-change-me-use-at-least-32-random-bytes-in-prod"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    SHARE_TOKEN_PEPPER: str = "dev-share-pepper-change-in-production"

    CORS_ORIGINS: List[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    RATE_LIMIT_AUTH_REQUESTS: int = 20
    RATE_LIMIT_AUTH_WINDOW_SECONDS: int = 60
    RATE_LIMIT_SOS_REQUESTS: int = 30
    RATE_LIMIT_SOS_WINDOW_SECONDS: int = 60

    ML_MODEL_PATH: str = str(BASE_DIR / "artifacts" / "models" / "rf_risk_model.joblib")
    ML_METADATA_PATH: str = str(BASE_DIR / "artifacts" / "models" / "rf_risk_metadata.json")

    NEARBY_ASSISTANCE_PROVIDER: str = "sample"

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: object) -> List[str]:
        if isinstance(v, str):
            v_str = v.strip()
            if v_str.startswith("["):
                return list(json.loads(v_str))
            return [item.strip() for item in v_str.split(",") if item.strip()]
        if isinstance(v, list):
            return [str(x) for x in v]
        return ["http://localhost:5173"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
