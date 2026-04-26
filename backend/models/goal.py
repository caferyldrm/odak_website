"""
Odak - Goal Modeli
Hedef tablosu şeması
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Float, Date, ForeignKey, Text
from sqlalchemy.orm import relationship

from database import Base


class Goal(Base):
    __tablename__ = "goals"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    category = Column(String(100), nullable=True)  # Örn: "kariyer", "sağlık", "eğitim"

    # Durum ve ilerleme
    status = Column(String(50), default="active")  # active, completed, paused, cancelled
    progress = Column(Float, default=0.0)  # 0.0 - 100.0
    target_date = Column(Date, nullable=True)

    # Zaman damgaları
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # İlişkiler
    user = relationship("User", back_populates="goals")
    tasks = relationship("Task", back_populates="goal", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Goal(id={self.id}, title='{self.title}', progress={self.progress}%)>"

    def calculate_progress(self):
        """Görevlere göre ilerlemeyi hesaplar"""
        if not self.tasks:
            return 0.0
        completed = sum(1 for task in self.tasks if task.is_completed)
        return round((completed / len(self.tasks)) * 100, 1)
