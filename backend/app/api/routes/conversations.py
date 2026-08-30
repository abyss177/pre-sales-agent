"""对话管理（后台）：列表 / 详情 / 转人工接手 / 人工回话。"""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_user
from app.core import session_manager
from app.models.db_models import Message, Session, User
from app.models.schemas import ApiResponse


class HumanMessageRequest(BaseModel):
    message: str

router = APIRouter(prefix="/api/v1/admin/conversations", tags=["conversations"])


@router.get("", response_model=ApiResponse)
async def list_conversations(
    status: str = "", q: str = "", db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    stmt = select(Session).order_by(Session.id.desc()).limit(200)
    rows = await db.scalars(stmt)
    out = []
    for s in rows:
        if status and s.status != status:
            continue
        last_msg = await db.scalar(
            select(Message).where(Message.session_id == s.id).order_by(Message.id.desc()).limit(1)
        )
        intent = last_msg.intent_score if last_msg else None
        out.append({
            "id": s.id, "status": s.status, "visitor_id": s.visitor_id,
            "source_page": s.source_page, "start_time": s.start_time,
            "last_message": last_msg.content[:80] if last_msg else "",
            "intent_score": intent,
            "transferred": s.status == "transferred",
        })
    return ApiResponse(data={"conversations": out})


@router.get("/{conversation_id}", response_model=ApiResponse)
async def detail(conversation_id: int, db: AsyncSession = Depends(get_db),
                 _: User = Depends(get_current_user)):
    sess = await db.get(Session, conversation_id)
    if sess is None:
        raise HTTPException(status_code=404, detail="会话不存在")
    msgs = await db.scalars(select(Message).where(
        Message.session_id == conversation_id).order_by(Message.id))
    return ApiResponse(data={
        "session": {"id": sess.id, "status": sess.status, "owner_sales_id": sess.owner_sales_id,
                    "start_time": sess.start_time},
        "messages": [
            {"id": m.id, "role": m.role, "content": m.content, "agent_type": m.agent_type,
             "intent_score": m.intent_score, "created_at": m.created_at}
            for m in msgs
        ],
    })


@router.post("/{conversation_id}/takeover", response_model=ApiResponse)
async def takeover(conversation_id: int, db: AsyncSession = Depends(get_db),
                   user: User = Depends(get_current_user)):
    """销售接手转人工会话。"""
    if user.role not in ("sales", "admin", "ops", "manager"):
        raise HTTPException(status_code=403, detail="无权限")
    await db.execute(update(Session).where(Session.id == conversation_id).values(
        status="active", owner_sales_id=user.id
    ))
    await db.commit()
    return ApiResponse(data={"status": "active", "owner": user.name})


@router.post("/{conversation_id}/message", response_model=ApiResponse)
async def send_human_message(conversation_id: int, body: HumanMessageRequest,
                             db: AsyncSession = Depends(get_db),
                             user: User = Depends(get_current_user)):
    """人工顾问向访客发送消息（补齐转人工闭环的「人工回复」一环）。"""
    if user.role not in ("sales", "admin", "ops", "manager"):
        raise HTTPException(status_code=403, detail="无权限")
    text = (body.message or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="消息不能为空")
    sess = await db.get(Session, conversation_id)
    if sess is None:
        raise HTTPException(status_code=404, detail="会话不存在")
    # 若尚未有人接手，发送即自动接手
    if sess.owner_sales_id is None:
        sess.status = "active"
        sess.owner_sales_id = user.id
    msg = await session_manager.add_message(
        db, conversation_id, "human", text, agent_type="human"
    )
    return ApiResponse(data={
        "message": {"id": msg.id, "role": msg.role, "content": msg.content, "agent_type": msg.agent_type},
    })


@router.post("/{conversation_id}/close", response_model=ApiResponse)
async def close_human_channel(conversation_id: int, db: AsyncSession = Depends(get_db),
                              user: User = Depends(get_current_user)):
    """人工顾问结束本次人工服务：关闭通道，客户回到 AI 顾问模式。"""
    if user.role not in ("sales", "admin", "ops", "manager"):
        raise HTTPException(status_code=403, detail="无权限")
    sess = await db.get(Session, conversation_id)
    if sess is None:
        raise HTTPException(status_code=404, detail="会话不存在")
    sess.status = "closed"
    sess.owner_sales_id = None
    # 通知客户：人工服务结束，回到 AI 模式（先入库，随历史/轮询推给访客端）
    await session_manager.add_message(
        db, conversation_id, "system",
        "本次人工服务已结束，AI 顾问已接管后续服务，随时为您解答。", agent_type="system",
    )
    return ApiResponse(data={"status": "closed"})
