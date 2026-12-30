"""Environment-backed configuration for the online portal."""
import os
from pathlib import Path
from typing import ClassVar

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def normalize_database_url(value: str) -> str:
    """Use the psycopg2 driver bundled in the production container."""

    for prefix in ("postgres://", "postgresql://", "postgresql+psycopg://"):
        if value.startswith(prefix):
            return value.replace(prefix, "postgresql+psycopg2://", 1)
    return value


def database_url() -> str:
    value = os.getenv("DATABASE_URL")
    if value:
        return normalize_database_url(value)
    return normalize_database_url("postgresql://{user}:{password}@{host}:{port}/{name}".format(
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", "postgres"),
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        name=os.getenv("DB_NAME", "superstore_portal"),
    ))


class Config:
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "local-development-only")
    SQLALCHEMY_DATABASE_URI = database_url()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS: ClassVar[dict] = {"pool_pre_ping": True, "pool_recycle": 300}
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 8
    DATA_FILE = BASE_DIR / "data" / "Sample - Superstore.csv"

def runtime_config():
    """Read environment on every app creation; fail closed for hosted services."""
    environment = os.getenv("APP_ENV", "local")
    secret = os.getenv("FLASK_SECRET_KEY", "local-development-only")
    secure = os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"
    if environment not in {"local", "test", "dev", "stage", "prod"}:
        raise RuntimeError("Unknown APP_ENV")
    if environment in {"dev", "stage", "prod"}:
        if not os.getenv("DATABASE_URL"):
            raise RuntimeError("Hosted environments require DATABASE_URL")
        if len(secret) < 32 or secret in {"local-development-only", "change-me-in-production"}:
            raise RuntimeError("Hosted environments require a strong FLASK_SECRET_KEY")
        if not secure:
            raise RuntimeError("Hosted environments require SESSION_COOKIE_SECURE=true")
    return {
        "APP_ENV": environment,
        "SECRET_KEY": secret,
        "SQLALCHEMY_DATABASE_URI": database_url(),
        "SESSION_COOKIE_SECURE": secure,
        "MAX_CONTENT_LENGTH": 1024 * 1024,
    }
