from contextlib import asynccontextmanager
import logging
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path
import time

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.config import settings
from app.database import Base, SessionLocal, engine, get_db
from app.models import DictEntry, User
from app.routers import admin, auth, dashboard, dictation, imports, wordbooks
from app.schemas import HealthOut
from app.seed import seed_database


def setup_logging() -> logging.Logger:
    log_dir = Path(settings.log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("snapdictate")
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        fmt = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
        file_handler = TimedRotatingFileHandler(
            log_dir / "app.log",
            when="midnight",
            backupCount=7,
            encoding="utf-8",
        )
        file_handler.setFormatter(fmt)
        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(fmt)
        logger.addHandler(file_handler)
        logger.addHandler(stream_handler)
    return logger


logger = setup_logging()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_database(db)
    if settings.app_env == "production" and settings.jwt_secret.startswith("dev_only_"):
        logger.warning("SECURITY WARNING: 生产环境请务必在 .env 中替换默认 JWT_SECRET！")
    logger.info("SnapDictate backend initialized | env=%s | db=%s", settings.app_env, engine.dialect.name)
    yield


app = FastAPI(
    title="拾词听写 SnapDictate API",
    version="0.1.0",
    description="面向日常阅读与备考的多源零摩擦英语听写复测后端接口",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_log_middleware(request: Request, call_next):
    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        cost_ms = round((time.perf_counter() - start) * 1000, 1)
        logger.exception("HTTP 500 | %s %s | %.1fms", request.method, request.url.path, cost_ms)
        raise
    cost_ms = round((time.perf_counter() - start) * 1000, 1)
    logger.info("HTTP %s | %s %s | %.1fms", response.status_code, request.method, request.url.path, cost_ms)
    return response


app.include_router(auth.router)
app.include_router(imports.router)
app.include_router(wordbooks.router)
app.include_router(dictation.router)
app.include_router(dashboard.router)
app.include_router(admin.router)


@app.get("/", tags=["运维健康检查"])
def root_info() -> dict[str, str]:
    return {
        "service": "拾词听写 SnapDictate API",
        "status": "running",
        "docs": "/docs",
        "health": "/api/health",
        "frontend_dev": "http://127.0.0.1:5173",
    }


@app.get("/api/health", response_model=HealthOut, tags=["运维健康检查"])
def health_check(db: Session = Depends(get_db)) -> HealthOut:
    db.execute(text("SELECT 1"))
    dict_count = db.scalar(select(func.count(DictEntry.id))) or 0
    user_count = db.scalar(select(func.count(User.id))) or 0
    return HealthOut(
        status="ok",
        database=engine.dialect.name,
        env=settings.app_env,
        dict_entries=dict_count,
        users=user_count,
    )
