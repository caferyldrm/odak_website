"""
Odak - Task Pydantic Şemaları
"""

from datetime import datetime, date
from typing import Optional
from pydantic import BaseModel, Field


class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    priority: int = Field(default=1, ge=1, le=4)
    due_date: Optional[date] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    is_completed: Optional[bool] = None
    priority: Optional[int] = Field(None, ge=1, le=4)
    due_date: Optional[date] = None
    notes: Optional[str] = None


class TaskResponse(BaseModel):
    id: int
    goal_id: int
    user_id: int
    title: str
    description: Optional[str] = None
    is_completed: bool
    priority: int
    order: int
    due_date: Optional[date] = None
    notes: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True
