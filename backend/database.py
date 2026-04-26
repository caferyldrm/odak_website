"""
Odak - Veritabanı Bağlantısı
SQLAlchemy engine, session ve Base yapılandırması
PostgreSQL (önerilen) veya SQLite (fallback) destekler
"""

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

from config import settings

# Veritabanı tipine göre engine ayarları
connect_args = {}
engine_kwargs = {
    "echo": settings.DEBUG,
}

if settings.DATABASE_URL.startswith("sqlite"):
    # SQLite için özel ayarlar
    connect_args["check_same_thread"] = False
else:
    # PostgreSQL pool ayarları
    engine_kwargs.update({
        "pool_size": 10,
        "max_overflow": 20,
        "pool_pre_ping": True,  # Bağlantı sağlığı kontrolü
    })

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    **engine_kwargs
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


def get_db():
    """Veritabanı oturumu oluşturup kapatır (dependency injection)"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Tüm tabloları oluşturur"""
    from models import user, goal, task, quiz, chat_message, mood  # noqa: F401
    Base.metadata.create_all(bind=engine)
