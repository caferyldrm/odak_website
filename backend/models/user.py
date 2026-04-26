"""
Odak - User Modeli
Kullanıcı tablosu şeması
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Float
from sqlalchemy.orm import relationship

from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)

    # Oyunlaştırma alanları
    streak = Column(Integer, default=0)  # Günlük seri sayısı
    xp = Column(Integer, default=0)  # Deneyim puanı
    level = Column(Integer, default=1)  # Seviye
    total_completed_tasks = Column(Integer, default=0)  # Toplam tamamlanan görev

    # Zaman damgaları
    created_at = Column(DateTime, default=datetime.utcnow)
    last_active = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # İlişkiler
    goals = relationship("Goal", back_populates="user", cascade="all, delete-orphan")
    tasks = relationship("Task", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User(id={self.id}, username='{self.username}', level={self.level})>"
