"""
Odak - Mood/Enerji Modeli
Kullanıcının günlük ruh hali ve enerji seviyesi takibi
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship

from database import Base


class MoodEntry(Base):
    __tablename__ = "mood_entries"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    mood = Column(Integer, nullable=False)     # 1-5 arası (1=çok kötü, 5=harika)
    energy = Column(Integer, nullable=False)   # 1-5 arası (1=tükenmiş, 5=enerjik)
    note = Column(Text, nullable=True)         # Opsiyonel kısa not

    created_at = Column(DateTime, default=datetime.utcnow)

    # İlişki
    user = relationship("User", backref="mood_entries")

    def __repr__(self):
        return f"<MoodEntry(mood={self.mood}, energy={self.energy})>"
