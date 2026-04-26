"""
Odak - Task Modeli
Görev tablosu şeması
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Date, ForeignKey, Text
from sqlalchemy.orm import relationship

from database import Base


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    goal_id = Column(Integer, ForeignKey("goals.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)

    # Durum ve öncelik
    is_completed = Column(Boolean, default=False)
    priority = Column(Integer, default=1)  # 1: Düşük, 2: Orta, 3: Yüksek, 4: Kritik
    order = Column(Integer, default=0)  # Sıralama

    # Tarihler
    due_date = Column(Date, nullable=True)
    notes = Column(Text, nullable=True)  # Görev notu / yansıma
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    # İlişkiler
    goal = relationship("Goal", back_populates="tasks")
    user = relationship("User", back_populates="tasks")
    quiz = relationship("Quiz", uselist=False, back_populates="task", cascade="all, delete-orphan")

    def __repr__(self):
        status = "✓" if self.is_completed else "○"
        return f"<Task [{status}] {self.title}>"

    def complete(self):
        """Görevi tamamla"""
        self.is_completed = True
        self.completed_at = datetime.utcnow()

    def uncomplete(self):
        """Görevi geri al"""
        self.is_completed = False
        self.completed_at = None
