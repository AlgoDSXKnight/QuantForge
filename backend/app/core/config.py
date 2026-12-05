from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    DATABASE_HOST: str
    DATABASE_PORT: int
    DATABASE_NAME: str
    DATABASE_USER: str
    DATABASE_PASSWORD: str

    API_TITLE: str
    API_VERSION: str

    SECRET_KEY: str
    ALGORITHM: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int

    # Existing manual-token configuration
    UPSTOX_ACCESS_TOKEN: str = ""

    # OAuth configuration
    UPSTOX_CLIENT_ID: str = ""
    UPSTOX_CLIENT_SECRET: str = ""
    UPSTOX_REDIRECT_URI: str = ""

    # Encryption
    UPSTOX_TOKEN_ENCRYPTION_KEY: str = ""

    # OpenAlgo Market Data Configuration
    OPENALGO_API_KEY: str = ""
    OPENALGO_HOST: str = "http://127.0.0.1:5000"
    OPENALGO_WS_URL: str = "ws://127.0.0.1:8765"

    # Fenix Broker Abstraction Configuration
    FENIX_BROKER: str = "paper"
    FENIX_CLIENT_ID: str = ""
    FENIX_PASSWORD: str = ""
    FENIX_TOTP_SECRET: str = ""

    # Application & Security
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]
    LOG_LEVEL: str = "INFO"
    ML_MODELS_DIR: str = str(BASE_DIR / "models_store")

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


settings = Settings()