"""Uygulamanın giriş noktası: uvicorn app.main:app"""

from fastapi import FastAPI

from app.config import get_app_version
from app.logging_mw import request_logging_middleware, setup_logging
from app.routes_health import router as health_router
from app.routes_tasks import router as tasks_router

setup_logging()

app = FastAPI(title="prodos-todo", version=get_app_version())
app.middleware("http")(request_logging_middleware)
app.include_router(health_router)
app.include_router(tasks_router)
