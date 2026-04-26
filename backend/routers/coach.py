"""
Odak - Coach Router
AI Koç API rotaları
"""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import get_db
from models.user import User
from models.goal import Goal
from models.task import Task
from models.quiz import Quiz
from models.chat_message import ChatMessage
from services.coach_service import analyze_user, get_goal_specific_advice, get_today_focus, build_user_context
from services.ai_service import (
    generate_task_quiz, generate_final_goal_quiz, generate_quiz_on_demand,
    generate_chat_response, generate_weekly_report, generate_smart_insights
)
from utils.dependencies import get_current_user

router = APIRouter(prefix="/api/coach", tags=["AI Koç"])


# ─── Pydantic Modelleri ───
class ChatMessage_Schema(BaseModel):
    message: str


@router.get("/analyze")
async def get_coach_analysis(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Kullanıcının genel durumunu analiz eder ve
    motivasyon mesajı ile yönlendirme üretir.
    """
    return analyze_user(db, current_user)


@router.get("/goal/{goal_id}")
async def get_goal_advice(
    goal_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Belirli bir hedef için detaylı analiz ve tavsiye verir."""
    return get_goal_specific_advice(db, current_user.id, goal_id)


@router.get("/today")
async def get_today_plan(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Bugünkü odak planını döndürür.
    Her hedef için günlük görev ve AI tavsiyesi içerir.
    """
    return get_today_focus(db, current_user)


# ─── 🧠 AI Sohbet (Chat) — Hafıza Destekli ───
@router.post("/chat")
async def chat_with_coach(
    body: ChatMessage_Schema,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Kullanıcının AI Koç ile sohbet etmesini sağlar.
    Mesajlar DB'ye kaydedilir, önceki mesajlar context olarak gönderilir.
    """
    message = body.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="Mesaj boş olamaz.")
    if len(message) > 500:
        raise HTTPException(status_code=400, detail="Mesaj en fazla 500 karakter olabilir.")

    # 1. Kullanıcının mesajını DB'ye kaydet
    user_msg = ChatMessage(
        user_id=current_user.id,
        role="user",
        content=message
    )
    db.add(user_msg)
    db.commit()

    # 2. Son 10 mesajı geçmiş olarak al
    recent_messages = db.query(ChatMessage).filter(
        ChatMessage.user_id == current_user.id
    ).order_by(ChatMessage.created_at.desc()).limit(10).all()

    # Tersine çevir (eski → yeni sıra)
    chat_history = [
        {"role": msg.role, "content": msg.content}
        for msg in reversed(recent_messages)
    ]

    # 3. Kullanıcı bağlamını oluştur
    user_context = build_user_context(db, current_user)

    # 4. AI'dan cevap al (chat history ile)
    response_text = await generate_chat_response(message, user_context, chat_history)

    # 5. AI cevabını da DB'ye kaydet
    ai_msg = ChatMessage(
        user_id=current_user.id,
        role="assistant",
        content=response_text
    )
    db.add(ai_msg)
    db.commit()

    return {
        "response": response_text,
        "context_used": True,
        "timestamp": ai_msg.created_at.isoformat() if ai_msg.created_at else None
    }


@router.get("/chat/history")
async def get_chat_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Son 50 sohbet mesajını döndürür."""
    messages = db.query(ChatMessage).filter(
        ChatMessage.user_id == current_user.id
    ).order_by(ChatMessage.created_at.asc()).limit(50).all()

    return {
        "messages": [
            {
                "id": msg.id,
                "role": msg.role,
                "content": msg.content,
                "timestamp": msg.created_at.isoformat() if msg.created_at else None
            }
            for msg in messages
        ]
    }


@router.delete("/chat/clear")
async def clear_chat_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Kullanıcının tüm sohbet geçmişini temizler."""
    db.query(ChatMessage).filter(
        ChatMessage.user_id == current_user.id
    ).delete()
    db.commit()
    return {"message": "Sohbet geçmişi temizlendi."}


# ─── 📊 Haftalık Rapor ───
@router.get("/weekly-report")
async def get_weekly_report(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Kullanıcının haftalık performans raporunu AI ile üretir.
    Güçlü yönler, gelişim alanları, skor ve haftanın tavsiyesi içerir.
    """
    user_context = build_user_context(db, current_user)
    report = await generate_weekly_report(user_context)
    return report


# ─── 💡 Akıllı İçgörüler ───
@router.get("/insights")
async def get_smart_insights(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Kullanıcı verisine dayalı 3 kişiselleştirilmiş AI içgörüsü üretir.
    """
    user_context = build_user_context(db, current_user)
    insights = await generate_smart_insights(user_context)
    return {"insights": insights}


# ─── Quiz Endpoint'leri ───
@router.get("/quiz/task/{task_id}")
async def get_task_ai_quiz(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Belirli bir görev için öğrenmeyi test eden yapay zekalı çoktan seçmeli 5 soruluk test üretir.
    On-demand: İstek geldiğinde anında AI ile üretir, DB polling yapmaz.
    """
    task = db.query(Task).filter(Task.id == task_id, Task.user_id == current_user.id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Görev bulunamadı.")
    goal = task.goal
    if not goal:
        raise HTTPException(status_code=404, detail="Hedef bulunamadı.")
    
    # On-demand quiz üret (async, timeout korumalı)
    try:
        quiz_questions = await generate_quiz_on_demand(goal.title, task.title, 5)
        return {"status": "ready", "quiz": quiz_questions}
    except Exception as e:
        print(f"Quiz on-demand generation failed: {e}")
        raise HTTPException(status_code=500, detail="Quiz oluşturulurken bir hata oluştu. Lütfen tekrar deneyin.")

@router.get("/quiz/goal/{goal_id}")
async def get_goal_final_ai_quiz(
    goal_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Tüm hedefi başarıyla tamamlayan kullanıcı için 5 soruluk son final sınavı üretir."""
    goal = db.query(Goal).filter(Goal.id == goal_id, Goal.user_id == current_user.id).first()
    if not goal:
        raise HTTPException(status_code=404, detail="Hedef bulunamadı.")
        
    quiz = generate_final_goal_quiz(goal.title, 5)
    return {"quiz": quiz}


# ─── 🏆 Başarımlar ───
@router.get("/achievements")
async def get_achievements(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Kullanıcının başarım durumunu hesaplar.
    Mevcut user verilerinden (streak, xp, level, total_completed_tasks) türetilir.
    """
    completed_goals = db.query(Goal).filter(
        Goal.user_id == current_user.id,
        Goal.status == "completed"
    ).count()

    achievements = [
        {
            "id": "first_step",
            "icon": "🎯",
            "title": "İlk Adım",
            "description": "İlk görevini tamamla",
            "unlocked": current_user.total_completed_tasks >= 1,
            "progress": min(current_user.total_completed_tasks, 1),
            "target": 1,
        },
        {
            "id": "fire_started",
            "icon": "🔥",
            "title": "Ateş Başladı",
            "description": "3 günlük seri yap",
            "unlocked": current_user.streak >= 3,
            "progress": min(current_user.streak, 3),
            "target": 3,
        },
        {
            "id": "momentum",
            "icon": "⚡",
            "title": "Momentum",
            "description": "7 günlük seri yap",
            "unlocked": current_user.streak >= 7,
            "progress": min(current_user.streak, 7),
            "target": 7,
        },
        {
            "id": "determined",
            "icon": "🌟",
            "title": "Azimli",
            "description": "30 günlük seri yap",
            "unlocked": current_user.streak >= 30,
            "progress": min(current_user.streak, 30),
            "target": 30,
        },
        {
            "id": "apprentice",
            "icon": "📚",
            "title": "Çırak",
            "description": "10 görev tamamla",
            "unlocked": current_user.total_completed_tasks >= 10,
            "progress": min(current_user.total_completed_tasks, 10),
            "target": 10,
        },
        {
            "id": "master",
            "icon": "💪",
            "title": "Usta",
            "description": "50 görev tamamla",
            "unlocked": current_user.total_completed_tasks >= 50,
            "progress": min(current_user.total_completed_tasks, 50),
            "target": 50,
        },
        {
            "id": "legend",
            "icon": "👑",
            "title": "Efsane",
            "description": "100 görev tamamla",
            "unlocked": current_user.total_completed_tasks >= 100,
            "progress": min(current_user.total_completed_tasks, 100),
            "target": 100,
        },
        {
            "id": "goal_hunter",
            "icon": "🎓",
            "title": "Hedef Avcısı",
            "description": "İlk hedefini tamamla",
            "unlocked": completed_goals >= 1,
            "progress": min(completed_goals, 1),
            "target": 1,
        },
        {
            "id": "level_5",
            "icon": "⭐",
            "title": "Yıldız",
            "description": "Seviye 5'e ulaş",
            "unlocked": current_user.level >= 5,
            "progress": min(current_user.level, 5),
            "target": 5,
        },
        {
            "id": "level_10",
            "icon": "💎",
            "title": "Elmas",
            "description": "Seviye 10'a ulaş",
            "unlocked": current_user.level >= 10,
            "progress": min(current_user.level, 10),
            "target": 10,
        },
    ]

    unlocked_count = sum(1 for a in achievements if a["unlocked"])

    return {
        "achievements": achievements,
        "unlocked_count": unlocked_count,
        "total_count": len(achievements),
    }
