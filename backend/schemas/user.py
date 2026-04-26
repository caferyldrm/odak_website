"""
Odak - User Pydantic Şemaları
İstek ve yanıt doğrulama şemaları
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field


# ─── Kayıt Şeması ───
class UserCreate(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_]+$")
    password: str = Field(..., min_length=6, max_length=100)


# ─── Giriş Şeması ───
class UserLogin(BaseModel):
    email: EmailStr
    password: str


# ─── Token Şeması ───
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    user_id: Optional[int] = None


# ─── Kullanıcı Yanıt Şeması ───
class UserResponse(BaseModel):
    id: int
    email: str
    username: str
    streak: int
    xp: int
    level: int
    total_completed_tasks: int
    created_at: datetime
    last_active: Optional[datetime] = None

    class Config:
        from_attributes = True


# ─── Kullanıcı Profil Güncelleme ───
class UserUpdate(BaseModel):
    username: Optional[str] = Field(None, min_length=3, max_length=50)
