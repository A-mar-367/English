from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

# 支持从 backend/.env 或仓库根目录 .env 读取环境变量
ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    app_env: str = "development"
    database_url: str = f"sqlite:///{(BACKEND_DIR / 'snapdictate_dev.db').as_posix()}"
    jwt_secret: str = "dev_only_replace_with_64_hex_random_secret_in_production"
    jwt_expire_hours: int = 72
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    log_dir: str = str(BACKEND_DIR / "logs")

    ocr_api_base: str = ""
    ocr_api_key: str = ""
    ocr_model: str = ""
    ocr_timeout_sec: int = 15

    model_config = SettingsConfigDict(
        env_file=(str(ROOT_DIR / ".env"), str(BACKEND_DIR / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


settings = Settings()
