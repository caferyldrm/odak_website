"""
Odak - Goal Servisi
Hedef oluşturma, güncelleme, silme ve otomatik alt görev üretme iş mantığı
"""

from datetime import datetime, date, timedelta
from typing import List, Optional
from sqlalchemy.orm import Session, joinedload

from models.goal import Goal
from models.task import Task
from schemas.goal import GoalCreate, GoalUpdate
from services.ai_service import generate_smart_tasks


def get_goals_by_user(db: Session, user_id: int) -> List[Goal]:
    """Kullanıcının tüm hedeflerini getirir (görevleri dahil)"""
    return db.query(Goal).options(joinedload(Goal.tasks)).filter(Goal.user_id == user_id).order_by(Goal.created_at.desc()).all()


def get_goal_by_id(db: Session, goal_id: int, user_id: int) -> Optional[Goal]:
    """Belirli bir hedefi getirir (kullanıcı sahipliği kontrolü ile)"""
    return db.query(Goal).filter(Goal.id == goal_id, Goal.user_id == user_id).first()


def create_goal(db: Session, user_id: int, goal_data: GoalCreate) -> Goal:
    """Yeni hedef oluşturur ve otomatik alt görevler üretir"""
    db_goal = Goal(
        user_id=user_id,
        title=goal_data.title,
        description=goal_data.description,
        category=goal_data.category,
        target_date=goal_data.target_date,
        status="active",
        progress=0.0,
    )
    db.add(db_goal)
    db.commit()
    db.refresh(db_goal)

    # Hedef tarihine kadar kaç gün var?
    total_days = 0
    if goal_data.target_date:
        total_days = (goal_data.target_date - date.today()).days
        if total_days < 1:
            total_days = 0

    # Otomatik akıllı görevler oluştur (Gemini AI destekli)
    # total_days > 0 ise günlük plan oluşturur
    auto_tasks = generate_smart_tasks(
        goal_title=goal_data.title,
        total_days=total_days,
        description=goal_data.description or ""
    )
    
    for i, task_title in enumerate(auto_tasks):
        due = None
        if goal_data.target_date and total_days > 0:
            # Her görevi sırasıyla günlere dağıt
            if len(auto_tasks) <= total_days:
                # Görev sayısı <= gün sayısı: her göreve 1 gün
                interval = max(1, total_days // len(auto_tasks))
                due = date.today() + timedelta(days=min(interval * (i + 1), total_days))
            else:
                # Görev sayısı > gün sayısı (olmamalı ama önlem)
                due = date.today() + timedelta(days=min(i + 1, total_days))

        db_task = Task(
            goal_id=db_goal.id,
            user_id=user_id,
            title=task_title,
            priority=2,
            order=i,
            due_date=due,
        )
        db.add(db_task)

    db.commit()
    db.refresh(db_goal)
    return db_goal


def update_goal(db: Session, goal: Goal, goal_data: GoalUpdate) -> Goal:
    """Hedefi günceller"""
    update_dict = goal_data.model_dump(exclude_unset=True)
    for key, value in update_dict.items():
        setattr(goal, key, value)
    goal.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(goal)
    return goal


def delete_goal(db: Session, goal: Goal) -> None:
    """Hedefi siler (cascade ile görevler de silinir)"""
    db.delete(goal)
    db.commit()


def recalculate_progress(db: Session, goal: Goal) -> Goal:
    """Görevlere göre hedefinilerleme yüzdesini yeniden hesaplar"""
    tasks = db.query(Task).filter(Task.goal_id == goal.id).all()
    if not tasks:
        goal.progress = 0.0
    else:
        completed = sum(1 for t in tasks if t.is_completed)
        goal.progress = round((completed / len(tasks)) * 100, 1)

    # Tümü tamamlandıysa hedefi de tamamla
    if goal.progress >= 100:
        goal.status = "completed"

    db.commit()
    db.refresh(goal)
    return goal
