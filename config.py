import os
from datetime import timedelta

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Base configuration shared across all StockSwap environments."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "stockswap-b2b-surplus-exchange-dev-key-2026")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        f"sqlite:///{os.path.join(BASE_DIR, 'instance', 'stockswap.db')}",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"connect_args": {"check_same_thread": False}}

    UPLOAD_ROOT = os.path.join(BASE_DIR, "uploads")
    PRODUCT_IMAGE_FOLDER = os.path.join(UPLOAD_ROOT, "product_images")
    BUSINESS_DOC_FOLDER = os.path.join(UPLOAD_ROOT, "business_documents")
    EXCHANGE_DOC_FOLDER = os.path.join(UPLOAD_ROOT, "exchange_documents")
    REPORT_EXPORT_FOLDER = os.path.join(BASE_DIR, "exports", "reports")

    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB upload limit
    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}
    ALLOWED_DOC_EXTENSIONS = {"pdf", "png", "jpg", "jpeg", "webp", "txt", "csv"}

    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    CURRENCY_SYMBOL = "₹"
    DEFAULT_RESERVATION_HOURS = 48
    ITEMS_PER_PAGE = 12


class DevelopmentConfig(Config):
    """Local development settings."""

    DEBUG = True


class TestingConfig(Config):
    """Isolated in-memory database configuration for PyTest."""

    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False


class ProductionConfig(Config):
    """Hardened production configuration."""

    DEBUG = False
    SESSION_COOKIE_SECURE = True


config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}



def audit_environment_config(mapping: dict) -> list[str]:
    """Identify insecure Flask runtime settings when running outside TESTING mode."""
    if mapping.get("TESTING"):
        return []
    warnings: list[str] = []
    secret = str(mapping.get("SECRET_KEY") or "")
    if len(secret) < 24 or "dev" in secret.lower():
        warnings.append("SECRET_KEY appears weak or relies on a development fallback.")
    if mapping.get("WTF_CSRF_ENABLED") is False:
        warnings.append("WTF_CSRF_ENABLED is disabled outside test environments.")
    if not mapping.get("SESSION_COOKIE_HTTPONLY", True):
        warnings.append("SESSION_COOKIE_HTTPONLY should remain enabled.")
    return warnings
