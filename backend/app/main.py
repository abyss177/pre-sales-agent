"""FastAPI 应用入口：注册路由、CORS、启动初始化。"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import (
    auth, chat, compliance, conversations, dashboard, knowledge, pricing, session, users,
)
from app.config.settings import get_settings
from app.models.db_models import Base, engine
from app.utils import logger

settings = get_settings()
log = logger.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动：建表 + 预置数据
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    from app.data.seed import seed_all
    await seed_all()
    log.info("骨架初始化完成")
    yield
    await engine.dispose()


app = FastAPI(title=settings.app_name, version=settings.version, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 路由
app.include_router(auth.router)
app.include_router(session.router)
app.include_router(chat.router)
app.include_router(knowledge.router)
app.include_router(pricing.router)
app.include_router(compliance.router)
app.include_router(conversations.router)
app.include_router(users.router)
app.include_router(dashboard.router)


@app.get("/health")
async def health():
    return {"code": 0, "data": {"status": "ok"}, "message": "ok"}
