"""会话接口：初始化 / 转人工。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.core import session_manager
from app.models.schemas import ApiResponse, SessionInitRequest

router = APIRouter(prefix="/api/v1", tags=["session"])


@router.post("/session/init", response_model=ApiResponse)
async def init_session(req: SessionInitRequest, db: AsyncSession = Depends(get_db)):
    # 访客刷新页面：带上旧会话 id 则复用，对话不丢；否则新建
    if req.session_id:
        existing = await session_manager.get_session(db, req.session_id)
        if existing is not None:
            return ApiResponse(data={"session_id": existing.id, "ws_token": ""})
    s = await session_manager.create_session(db, source_page=req.visitor_page)
    return ApiResponse(data={"session_id": s.id, "ws_token": ""})


@router.post("/transfer/request", response_model=ApiResponse)
async def request_transfer(payload: dict, db: AsyncSession = Depends(get_db)):
    session_id = payload.get("session_id")
    if not session_id:
        raise HTTPException(status_code=400, detail="缺少 session_id")
    await session_manager.transfer_session(db, session_id)
    return ApiResponse(data={"status": "transferred", "message": "已通知人工顾问，请稍候"})
