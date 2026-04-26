"""
╔══════════════════════════════════════════════════╗
║                    O D A K                       ║
║       Kişisel Üretkenlik & Hedef Takip           ║
║              FastAPI Backend                     ║
╚══════════════════════════════════════════════════╝

Ana uygulama giriş noktası.
Tüm router'ları, middleware'leri ve veritabanı yapılandırmasını yükler.
Jinja2 şablon motoru ile Bootstrap 5 dark tema frontend sunar.
"""

import sys
import os

# Backend klasörünü Python yoluna ekle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from config import settings
from database import init_db

# ─── Yollar ───
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, "..", "frontend")
TEMPLATES_DIR = os.path.join(FRONTEND_DIR, "templates")
STATIC_DIR = os.path.join(FRONTEND_DIR, "static")

# ─── FastAPI Uygulaması ───
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Kişisel üretkenlik ve hedef takip uygulaması",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ─── CORS Middleware ───
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Jinja2 Şablon Motoru ───
templates = Jinja2Templates(directory=TEMPLATES_DIR)

# ─── Statik Dosyalar ───
if os.path.exists(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# ─── Router'ları Dahil Et ───
from routers.auth import router as auth_router
from routers.goals import router as goals_router
from routers.tasks import router as tasks_router
from routers.coach import router as coach_router

app.include_router(auth_router)
app.include_router(goals_router)
app.include_router(tasks_router)
app.include_router(coach_router)


# ─── Sayfa Rotaları ───
@app.get("/", tags=["Sayfalar"])
async def page_index(request: Request):
    """Giriş / Kayıt sayfası"""
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/dashboard", tags=["Sayfalar"])
async def page_dashboard(request: Request):
    """Kontrol paneli sayfası"""
    return templates.TemplateResponse("dashboard.html", {"request": request})


@app.get("/ai-koc", tags=["Sayfalar"])
async def page_ai_koc(request: Request):
    """AI Koç sayfası"""
    return templates.TemplateResponse("ai_koc.html", {"request": request})


@app.get("/pomodoro", tags=["Sayfalar"])
async def page_pomodoro(request: Request):
    """Pomodoro Timer sayfası"""
    return templates.TemplateResponse("pomodoro.html", {"request": request})


@app.get("/basarimlar", tags=["Sayfalar"])
async def page_basarimlar(request: Request):
    """Başarımlar sayfası"""
    return templates.TemplateResponse("basarimlar.html", {"request": request})


@app.get("/takvim", tags=["Sayfalar"])
async def page_takvim(request: Request):
    """Takvim görünümü sayfası"""
    return templates.TemplateResponse("takvim.html", {"request": request})


@app.get("/istatistik", tags=["Sayfalar"])
async def page_istatistik(request: Request):
    """İstatistik sayfası"""
    return templates.TemplateResponse("istatistik.html", {"request": request})


# ─── Uygulama Başlangıcı ───
@app.on_event("startup")
async def startup_event():
    """Uygulama başladığında veritabanı tablolarını oluşturur"""
    print("=" * 50)
    print("   ODAK - Kisisel Uretkenlik Uygulamasi")
    print(f"   Surum: {settings.APP_VERSION}")
    print(f"   Debug: {settings.DEBUG}")
    print("=" * 50)
    init_db()
    print("[OK] Veritabani tablolari hazir.")


# ─── Sağlık Kontrolü ───
@app.get("/api/health", tags=["Sistem"])
async def health_check():
    """API sağlık kontrolü"""
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION
    }


# ─── Doğrudan Çalıştırma ───
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
