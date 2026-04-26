"""
Odak - Tasks Router
Görev CRUD ve toggle API rotaları
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from models.user import User
from models.task import Task
from schemas.task import TaskCreate, TaskUpdate, TaskResponse
from services.task_service import (
    get_tasks_by_goal,
    get_task_by_id,
    create_task,
    update_task,
    toggle_task,
    delete_task,
)
from services.goal_service import get_goal_by_id, recalculate_progress
from utils.dependencies import get_current_user

router = APIRouter(prefix="/api", tags=["Görevler"])


@router.get("/goals/{goal_id}/tasks", response_model=List[TaskResponse])
async def list_tasks(
    goal_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Belirli bir hedefe ait görevleri listeler"""
    goal = get_goal_by_id(db, goal_id, current_user.id)
    if not goal:
        raise HTTPException(status_code=404, detail="Hedef bulunamadı.")
    return get_tasks_by_goal(db, goal_id, current_user.id)


@router.post("/goals/{goal_id}/tasks", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_new_task(
    goal_id: int,
    task_data: TaskCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Hedefe yeni görev ekler"""
    goal = get_goal_by_id(db, goal_id, current_user.id)
    if not goal:
        raise HTTPException(status_code=404, detail="Hedef bulunamadı.")
    task = create_task(db, goal_id, current_user.id, task_data)
    # İlerlemeyi güncelle
    recalculate_progress(db, goal)
    return task


@router.put("/tasks/{task_id}", response_model=TaskResponse)
async def update_existing_task(
    task_id: int,
    task_data: TaskUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Görevi günceller"""
    task = get_task_by_id(db, task_id, current_user.id)
    if not task:
        raise HTTPException(status_code=404, detail="Görev bulunamadı.")
    return update_task(db, task, task_data)


@router.post("/tasks/{task_id}/toggle", response_model=TaskResponse)
async def toggle_task_completion(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Görevi tamamla / geri al (toggle) — XP otomatik güncellenir"""
    task = get_task_by_id(db, task_id, current_user.id)
    if not task:
        raise HTTPException(status_code=404, detail="Görev bulunamadı.")

    # Sıralı tamamlanma kontrolü (Sadece tamamlanmak isteniyorsa)
    if not task.is_completed:
        previous_uncompleted = db.query(Task).filter(
            Task.goal_id == task.goal_id,
            Task.order < task.order,
            Task.is_completed == False
        ).first()
        if previous_uncompleted:
            raise HTTPException(
                status_code=400, 
                detail="Lütfen görevleri sırasıyla tamamlayın. Eksiğiniz var."
            )

    result = toggle_task(db, task, current_user)

    # Hedef ilerlemesini güncelle
    goal = get_goal_by_id(db, task.goal_id, current_user.id)
    if goal:
        recalculate_progress(db, goal)

    return result


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_existing_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Görevi siler"""
    task = get_task_by_id(db, task_id, current_user.id)
    if not task:
        raise HTTPException(status_code=404, detail="Görev bulunamadı.")

    goal_id = task.goal_id
    delete_task(db, task)

    # İlerlemeyi güncelle
    goal = get_goal_by_id(db, goal_id, current_user.id)
    if goal:
        recalculate_progress(db, goal)
