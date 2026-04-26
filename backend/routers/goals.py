"""
Odak - Goals Router
Hedef CRUD API rotaları
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from models.user import User
from schemas.goal import GoalCreate, GoalUpdate, GoalResponse
from services.goal_service import (
    get_goals_by_user,
    get_goal_by_id,
    create_goal,
    update_goal,
    delete_goal,
)
from utils.dependencies import get_current_user


router = APIRouter(prefix="/api/goals", tags=["Hedefler"])


@router.get("/", response_model=List[GoalResponse])
async def list_goals(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Kullanıcının tüm hedeflerini listeler"""
    goals = get_goals_by_user(db, current_user.id)
    return goals


@router.post("/", response_model=GoalResponse, status_code=status.HTTP_201_CREATED)
async def create_new_goal(
    goal_data: GoalCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Yeni hedef oluşturur.
    Otomatik olarak kategoriye uygun alt görevler de üretilir.
    Quiz'ler görev tamamlanırken on-demand üretilir.
    """
    goal = create_goal(db, current_user.id, goal_data)
    return goal


@router.get("/{goal_id}", response_model=GoalResponse)
async def get_goal(
    goal_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Belirli bir hedefi getirir"""
    goal = get_goal_by_id(db, goal_id, current_user.id)
    if not goal:
        raise HTTPException(status_code=404, detail="Hedef bulunamadı.")
    return goal


@router.put("/{goal_id}", response_model=GoalResponse)
async def update_existing_goal(
    goal_id: int,
    goal_data: GoalUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Hedefi günceller"""
    goal = get_goal_by_id(db, goal_id, current_user.id)
    if not goal:
        raise HTTPException(status_code=404, detail="Hedef bulunamadı.")
    return update_goal(db, goal, goal_data)


@router.delete("/{goal_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_existing_goal(
    goal_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Hedefi ve tüm alt görevlerini siler"""
    goal = get_goal_by_id(db, goal_id, current_user.id)
    if not goal:
        raise HTTPException(status_code=404, detail="Hedef bulunamadı.")
    delete_goal(db, goal)
