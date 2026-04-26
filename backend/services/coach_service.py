"""
Odak - AI Koç Servisi
Kullanıcının hedef ve görev durumunu analiz ederek
kural tabanlı motivasyon mesajları üreten asistan servisi
"""

from datetime import datetime, date
from typing import List, Dict, Optional
from sqlalchemy.orm import Session

from models.user import User
from models.goal import Goal
from models.task import Task
from services.ai_service import generate_daily_smart_advice


def analyze_user(db: Session, user: User) -> Dict:
    """
    Kullanıcının tüm hedef ve görev verilerini analiz eder.
    3 durumdan birini belirler: good, slowing, critical
    """
    goals = db.query(Goal).filter(Goal.user_id == user.id, Goal.status == "active").all()

    if not goals:
        return {
            "status": "no_goals",
            "message": "Henüz aktif bir hedefin yok. İlk hedefini oluşturarak başla! 🚀",
            "tip": "Küçük ve ölçülebilir bir hedef belirlemek, motivasyonunu yüksek tutmanın en iyi yoludur.",
            "emoji": "🎯",
            "goals_analysis": [],
            "overall_progress": 0,
            "total_tasks": 0,
            "completed_tasks": 0,
        }

    # Genel istatistikler
    total_tasks = 0
    completed_tasks = 0
    goals_analysis = []

    for goal in goals:
        tasks = db.query(Task).filter(Task.goal_id == goal.id).all()
        goal_total = len(tasks)
        goal_completed = sum(1 for t in tasks if t.is_completed)
        goal_progress = (goal_completed / goal_total * 100) if goal_total > 0 else 0

        total_tasks += goal_total
        completed_tasks += goal_completed

        # Zaman analizi
        time_analysis = analyze_time(goal)

        goals_analysis.append({
            "id": goal.id,
            "title": goal.title,
            "category": goal.category,
            "total_tasks": goal_total,
            "completed_tasks": goal_completed,
            "progress": round(goal_progress, 1),
            "target_date": str(goal.target_date) if goal.target_date else None,
            "time_analysis": time_analysis,
        })

    overall_progress = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0

    # ─── Durum Analizi ───
    status, message, tip, emoji = determine_status(
        overall_progress, goals_analysis, user
    )

    return {
        "status": status,
        "message": message,
        "tip": tip,
        "emoji": emoji,
        "goals_analysis": goals_analysis,
        "overall_progress": round(overall_progress, 1),
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "streak": user.streak,
        "level": user.level,
        "xp": user.xp,
    }


def analyze_time(goal: Goal) -> Dict:
    """Hedef tarihine göre zaman analizi yapar"""
    if not goal.target_date:
        return {
            "has_deadline": False,
            "time_passed_pct": 0,
            "days_remaining": None,
            "days_total": None,
        }

    today = date.today()
    created_date = goal.created_at.date() if goal.created_at else today

    total_days = (goal.target_date - created_date).days
    days_passed = (today - created_date).days
    days_remaining = (goal.target_date - today).days

    if total_days <= 0:
        time_passed_pct = 100
    else:
        time_passed_pct = min(100, (days_passed / total_days) * 100)

    return {
        "has_deadline": True,
        "time_passed_pct": round(time_passed_pct, 1),
        "days_remaining": max(0, days_remaining),
        "days_total": total_days,
    }


def determine_status(overall_progress: float, goals_analysis: List[Dict], user: User):
    """
    3 durumdan birini belirler:
    - good: İyi gidiyor
    - slowing: Aksama var
    - critical: Kritik durum
    """

    # ─── Kritik Durum Kontrolü ───
    for goal in goals_analysis:
        time = goal["time_analysis"]
        if time["has_deadline"]:
            time_pct = time["time_passed_pct"]
            task_pct = goal["progress"]

            # Zaman %50+ geçmiş ama görevler %25 altında
            if time_pct >= 50 and task_pct < 25:
                return (
                    "critical",
                    f"⚠️ \"{goal['title']}\" hedefinde sürenin %{int(time_pct)}'i bitti "
                    f"ama görevlerin sadece %{int(task_pct)}'i tamamlandı. Tempoyu artırma vakti!",
                    f"Kalan {time['days_remaining']} gün içinde odaklanman gereken en önemli görevi belirle ve bugün başla.",
                    "🔴",
                )

            # Süre dolmak üzere
            if time["days_remaining"] is not None and time["days_remaining"] <= 3 and task_pct < 80:
                return (
                    "critical",
                    f"🚨 \"{goal['title']}\" hedefine sadece {time['days_remaining']} gün kaldı! "
                    f"Görevlerin %{int(task_pct)}'i tamamlandı. Son sprint zamanı!",
                    "Bugün en az 2 görevi tamamlamayı hedefle. Her küçük adım seni hedefe yaklaştırır.",
                    "🔴",
                )

    # ─── Aksama Durumu Kontrolü ───
    if overall_progress < 30 and len(goals_analysis) > 0:
        # Görevlerin çoğu tamamlanmamış
        incomplete_goals = [g for g in goals_analysis if g["progress"] < 30]
        if incomplete_goals:
            goal_name = incomplete_goals[0]["title"]
            return (
                "slowing",
                f"Bugün biraz yavaşladık mı? \"{goal_name}\" hedefinde henüz %{int(incomplete_goals[0]['progress'])} ilerleme var. "
                f"Odaklanmanı artırmak için en küçük görevden başlamaya ne dersin?",
                "2 dakikalık kural: Eğer bir görev 2 dakikadan az sürüyorsa, şimdi yap! Bu momentum sana güç verecek.",
                "🟡",
            )

    # Streak kırılmışsa
    if user.streak == 0 and user.total_completed_tasks > 0:
        return (
            "slowing",
            "Serini kaybetmişsin ama sorun değil! Bugün tek bir görev tamamlayarak yeni bir seri başlat. 💪",
            "Her büyük başarı tek bir adımla başlar. Bugünkü o adımı at.",
            "🟡",
        )

    # ─── İyi Gidiyor Durumu ───
    if overall_progress >= 60:
        best_goal = max(goals_analysis, key=lambda g: g["progress"])
        return (
            "good",
            f"Harika gidiyorsun! 🎉 \"{best_goal['title']}\" hedefinde %{int(best_goal['progress'])} ilerleme kaydettin. "
            f"Bu hızla gidersen vaktinden önce ulaşabilirsin!",
            "Momentumunu koru! Her gün en az bir görev tamamlamak seni zirveye taşır.",
            "🟢",
        )

    if user.streak > 0:
        return (
            "good",
            f"Zinciri kırmadın! 🔥 {user.streak} günlük serin devam ediyor. "
            f"Bu disiplinle hedeflerine ulaşman an meselesi!",
            "Bugün de en az bir görev tamamlayarak serini sürdür.",
            "🟢",
        )

    # Varsayılan: nötr / hafif pozitif
    if overall_progress > 0:
        return (
            "slowing",
            f"Görevlerinin %{int(overall_progress)}'ini tamamladın. Güzel bir başlangıç! "
            f"Şimdi bir sonraki göreve odaklanma zamanı.",
            "Pomodoro tekniğini dene: 25 dakika odaklan, 5 dakika mola ver. Verimlilik katlanır!",
            "🟡",
        )

    return (
        "slowing",
        "Hedeflerin hazır, şimdi harekete geçme zamanı! İlk görevini tamamlayarak başla. 🚀",
        "Başlamak bitirmenin yarısıdır. En kolay görevi seç ve hemen başla!",
        "🟡",
    )


def get_goal_specific_advice(db: Session, user_id: int, goal_id: int) -> Dict:
    """Belirli bir hedef için detaylı analiz ve tavsiye üretir"""
    goal = db.query(Goal).filter(Goal.id == goal_id, Goal.user_id == user_id).first()
    if not goal:
        return {"error": "Hedef bulunamadı."}

    tasks = db.query(Task).filter(Task.goal_id == goal_id).all()
    total = len(tasks)
    completed = sum(1 for t in tasks if t.is_completed)
    pending = [t for t in tasks if not t.is_completed]
    progress = (completed / total * 100) if total > 0 else 0

    time_info = analyze_time(goal)

    # Bir sonraki görev önerisi
    next_task = None
    if pending:
        # En düşük öncelikli (en kolay) görevden başla
        pending.sort(key=lambda t: (t.priority, t.order))
        next_task = {
            "id": pending[0].id,
            "title": pending[0].title,
            "priority": pending[0].priority,
        }

    return {
        "goal_title": goal.title,
        "progress": round(progress, 1),
        "total_tasks": total,
        "completed_tasks": completed,
        "remaining_tasks": total - completed,
        "time_analysis": time_info,
        "next_task": next_task,
    }


def get_today_focus(db: Session, user: User) -> Dict:
    """
    Kullanıcının bugün odaklanması gereken hedef ve görevi belirler.
    AI Koç 'Bugünün Planı' özelliği.
    """
    goals = db.query(Goal).filter(Goal.user_id == user.id, Goal.status == "active").all()

    if not goals:
        return {
            "has_plan": False,
            "message": "Henüz aktif hedefin yok. Bir hedef oluşturarak başla!",
        }

    today_plans = []

    for goal in goals:
        tasks = db.query(Task).filter(Task.goal_id == goal.id).order_by(Task.order).all()
        pending = [t for t in tasks if not t.is_completed]
        completed_count = sum(1 for t in tasks if t.is_completed)
        total_count = len(tasks)
        progress = (completed_count / total_count * 100) if total_count > 0 else 0

        if not pending:
            continue

        # Bugünkü gün numarası (hedef oluşturulduğundan bu yana)
        created = goal.created_at.date() if goal.created_at else date.today()
        day_number = (date.today() - created).days + 1

        # Bir sonraki görev
        next_task = pending[0]

        # Günlük tavsiye üret (Yapay Zeka Destekli)
        daily_advice = generate_daily_smart_advice(
            goal_title=goal.title,
            next_task_title=next_task.title,
            day_number=day_number
        )

        today_plans.append({
            "goal_id": goal.id,
            "goal_title": goal.title,
            "category": goal.category,
            "day_number": day_number,
            "progress": round(progress, 1),
            "total_tasks": total_count,
            "completed_tasks": completed_count,
            "next_task": {
                "id": next_task.id,
                "title": next_task.title,
            },
            "daily_advice": daily_advice,
            "all_tasks": [
                {
                    "id": t.id,
                    "title": t.title,
                    "is_completed": t.is_completed,
                    "order": t.order,
                }
                for t in tasks
            ],
        })

    if not today_plans:
        return {
            "has_plan": False,
            "message": "Tebrikler! Tüm görevlerini tamamladın! 🎉",
        }

    return {
        "has_plan": True,
        "plans": today_plans,
    }


def build_user_context(db: Session, user: User) -> Dict:
    """
    AI servislerine göndermek için kullanıcının tüm bağlam verisini toplar.
    Chat, weekly report ve insights için kullanılır.
    """
    goals = db.query(Goal).filter(Goal.user_id == user.id, Goal.status == "active").all()

    goals_data = []
    for goal in goals:
        tasks = db.query(Task).filter(Task.goal_id == goal.id).order_by(Task.order).all()
        total = len(tasks)
        completed = sum(1 for t in tasks if t.is_completed)
        pending = [t for t in tasks if not t.is_completed]
        progress = round((completed / total * 100), 1) if total > 0 else 0

        # Zaman analizi
        time_info = analyze_time(goal)

        goal_data = {
            "title": goal.title,
            "category": goal.category or "belirtilmemiş",
            "progress": progress,
            "total_tasks": total,
            "completed_tasks": completed,
            "next_task": pending[0].title if pending else None,
            "days_remaining": time_info.get("days_remaining"),
        }
        goals_data.append(goal_data)

    return {
        "username": user.username,
        "level": user.level,
        "xp": user.xp,
        "streak": user.streak,
        "total_completed_tasks": user.total_completed_tasks,
        "goals": goals_data,
    }

