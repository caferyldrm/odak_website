"""
Odak - Task Servisi
Görev CRUD işlemleri ve oyunlaştırma mantığı
"""

from datetime import datetime
from typing import List, Optional
from sqlalchemy.orm import Session

from models.task import Task
from models.user import User
from schemas.task import TaskCreate, TaskUpdate


def get_tasks_by_goal(db: Session, goal_id: int, user_id: int) -> List[Task]:
    """Belirli bir hedefe ait görevleri getirir"""
    return db.query(Task).filter(
        Task.goal_id == goal_id,
        Task.user_id == user_id
    ).order_by(Task.order, Task.created_at).all()


def get_task_by_id(db: Session, task_id: int, user_id: int) -> Optional[Task]:
    """Belirli bir görevi getirir"""
    return db.query(Task).filter(Task.id == task_id, Task.user_id == user_id).first()


def create_task(db: Session, goal_id: int, user_id: int, task_data: TaskCreate) -> Task:
    """Yeni görev oluşturur"""
    # Sıralama numarası: mevcut görev sayısı
    max_order = db.query(Task).filter(Task.goal_id == goal_id).count()

    db_task = Task(
        goal_id=goal_id,
        user_id=user_id,
        title=task_data.title,
        description=task_data.description,
        priority=task_data.priority,
        due_date=task_data.due_date,
        order=max_order,
    )
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task


def update_task(db: Session, task: Task, task_data: TaskUpdate) -> Task:
    """Görevi günceller"""
    update_dict = task_data.model_dump(exclude_unset=True)

    for key, value in update_dict.items():
        if key == "is_completed" and value:
            task.complete()
        elif key == "is_completed" and not value:
            task.uncomplete()
        else:
            setattr(task, key, value)

    db.commit()
    db.refresh(task)
    return task


def toggle_task(db: Session, task: Task, user: User) -> Task:
    """Görevi tamamla/geri al ve XP güncelle"""
    if task.is_completed:
        task.uncomplete()
        # XP geri al
        user.xp = max(0, user.xp - 10)
        user.total_completed_tasks = max(0, user.total_completed_tasks - 1)
    else:
        task.complete()
        # XP ekle
        user.xp += 10
        user.total_completed_tasks += 1

        # Seviye hesaplama (her 100 XP = 1 level)
        user.level = (user.xp // 100) + 1

    db.commit()
    db.refresh(task)
    db.refresh(user)
    return task


def delete_task(db: Session, task: Task) -> None:
    """Görevi siler"""
    db.delete(task)
    db.commit()
