"""
Odak - Uygulama Yapılandırması
Ortam değişkenleri ve JWT ayarları
"""

import os
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
env_path = os.path.join(BASE_DIR, ".env")
load_dotenv(dotenv_path=env_path)

class Settings:
    # Uygulama Ayarları
    APP_NAME: str = "Odak"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = os.getenv("DEBUG", "True").lower() == "true"

    # Veritabanı Ayarları
    # Geliştirme için SQLite, üretim için PostgreSQL
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "sqlite:///./odak.db"
    )

    # JWT Ayarları
    SECRET_KEY: str = os.getenv(
        "SECRET_KEY",
        "odak-super-secret-key-change-in-production-2024"
    )
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440")  # 24 saat
    )

    # CORS Ayarları
    ALLOWED_ORIGINS: list = [
        "http://localhost:8000",
        "http://localhost:3000",
        "http://127.0.0.1:8000",
        "http://127.0.0.1:3000",
    ]


settings = Settings()
