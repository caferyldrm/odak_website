"""
Odak - Auth Router
Kullanıcı kayıt, giriş ve profil API rotaları
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from models.user import User
from schemas.user import UserCreate, UserLogin, UserResponse, Token
from services.auth_service import (
    get_user_by_email,
    get_user_by_username,
    create_user,
    authenticate_user,
    create_access_token,
)
from utils.dependencies import get_current_user

router = APIRouter(prefix="/api/auth", tags=["Kimlik Doğrulama"])


# ─── KAYIT ───
@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(user_data: UserCreate, db: Session = Depends(get_db)):
    """
    Yeni kullanıcı kaydı oluşturur.
    - E-posta ve kullanıcı adı benzersiz olmalıdır.
    - Şifre bcrypt ile hashlenir.
    """
    # E-posta kontrolü
    if get_user_by_email(db, user_data.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bu e-posta adresi zaten kullanımda."
        )

    # Kullanıcı adı kontrolü
    if get_user_by_username(db, user_data.username):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bu kullanıcı adı zaten alınmış."
        )

    # Kullanıcı oluştur
    user = create_user(db, user_data)
    return user


# ─── GİRİŞ ───
@router.post("/login", response_model=Token)
async def login(user_data: UserLogin, db: Session = Depends(get_db)):
    """
    Kullanıcı girişi yapar ve JWT token döndürür.
    - E-posta ve şifre doğrulanır.
    - Başarılı girişte access_token verilir.
    """
    user = authenticate_user(db, user_data.email, user_data.password)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-posta veya şifre hatalı.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # JWT token oluştur
    access_token = create_access_token(data={"sub": str(user.id)})

    return Token(access_token=access_token, token_type="bearer")


# ─── PROFİL ───
@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    """
    Mevcut oturum açmış kullanıcının profil bilgilerini döndürür.
    Korumalı endpoint — geçerli JWT token gerektirir.
    """
    return current_user
