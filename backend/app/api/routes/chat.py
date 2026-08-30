"""消息接口：发送（Agent 入口）+ SSE 流式 + 历史。"""
import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.orchestrator import run_agent
from app.api.deps import get_db
from app.config.settings import get_settings
from app.core import session_manager
from app.models.db_models import Quotation, Session
from app.models.schemas import ApiResponse, ChatSendRequest, ChatStreamRequest
from app.utils import logger

log = logger.get_logger(__name__)
settings = get_settings()

router = APIRouter(prefix="/api/v1", tags=["chat"])

# 转人工意图关键词
TRANSFER_KEYWORDS = ("转人工", "转接人工", "人工客服", "人工顾问", "找人工", "真人服务", "联系人工")
# 放弃人工、回到 AI 关键词（先于转人工判定，避免"不找人工"这类被误判成转人工）
BACK_TO_AI_KEYWORDS = (
    "回到ai", "返回ai", "不要人工", "取消人工", "不需要人工", "不要客服", "回ai",
    "退出人工", "不找人工", "不用人工", "转回ai", "切回ai", "人工再见", "算了人工",
)


def is_transfer_request(message: str) -> bool:
    m = message.lower()
    return any(kw in m for kw in TRANSFER_KEYWORDS)


def is_back_to_ai_request(message: str) -> bool:
    m = message.lower()
    return any(kw in m for kw in BACK_TO_AI_KEYWORDS)


def _elapsed_seconds(created_at) -> float:
    """安全计算消息年龄（秒），兼容 naive / aware datetime。"""
    if created_at is None:
        return 0.0
    if created_at.tzinfo is not None:
        return (datetime.utcnow().replace(tzinfo=timezone.utc) - created_at).total_seconds()
    return (datetime.utcnow() - created_at).total_seconds()


async def _release_to_ai(db: AsyncSession, sess: Session, note: str) -> None:
    """把会话从人工交回 AI：清空接管人、置 active、插入系统提示。"""
    sess.owner_sales_id = None
    sess.status = "active"
    await session_manager.add_message(db, sess.id, "system", note, agent_type="system")


def _history_to_dicts(msgs) -> list[dict]:
    return [
        {"id": m.id, "role": m.role, "content": m.content, "agent_type": m.agent_type,
         "intent_score": m.intent_score, "intent": m.intent}
        for m in msgs
    ]


async def _process(db: AsyncSession, session_id: int, message: str) -> dict:
    """公共处理：落库用户消息 → 路由（人工/AI）→ 落库 AI 回复 → 返回结构化结果。"""
    sess = await session_manager.get_session(db, session_id)
    if sess is None:
        raise HTTPException(status_code=404, detail="会话不存在")

    # 记录本次消息之前的状态：最后一条消息 + 最后一条人工消息（用于判断人工是否长时间沉默）
    last_before = await session_manager.get_last_message(db, session_id)
    last_human = await session_manager.get_last_human_message(db, session_id)

    # 落库用户消息
    await session_manager.add_message(db, session_id, "user", message)

    # 访客主动放弃人工，回到 AI（先于转人工判定，避免"不找人工"这类被误判成转人工）
    if sess.owner_sales_id is not None and is_back_to_ai_request(message):
        await _release_to_ai(db, sess, "已为您切换回 AI 顾问服务。")

    # 转人工请求
    if is_transfer_request(message):
        if sess.owner_sales_id is not None:
            # 已有人工接管，不再重复转接，直接路由给人工
            return {
                "reply": "",
                "next_step": "human",
                "routed_to_human": True,
                "message_id": None,
            }
        await session_manager.transfer_session(db, session_id)
        return {
            "reply": "",
            "next_step": "transfer_human",
            "transfer": True,
            "message_id": None,
        }

    # 已有人工接管：路由给人工；但人工长时间沉默则自动交回 AI，不让客户干等
    if sess.owner_sales_id is not None:
        timeout_sec = settings.HUMAN_RESPONSE_TIMEOUT_MIN * 60
        human_stale = (
            last_human is not None
            and _elapsed_seconds(last_human.created_at) > timeout_sec
        ) or (
            last_human is None
            and last_before is not None
            and last_before.role == "user"
            and _elapsed_seconds(last_before.created_at) > timeout_sec
        )
        if human_stale:
            await _release_to_ai(db, sess, "人工顾问较长时间未回复，已为您切换回 AI 顾问服务。")
        else:
            return {
                "reply": "",
                "next_step": "human",
                "routed_to_human": True,
                "message_id": None,
            }

    # 其余情况（未转人工 / 已释放回 AI）：走 Agent
    # 历史 + 轮数
    history = await session_manager.get_history(db, session_id)
    rounds = sum(1 for h in history if h.role == "user")

    # 跑 Agent（rounds = 已发生的用户消息数，含当前这条）
    state = await run_agent(db, session_id, message, _history_to_dicts(history), rounds=rounds)
    final_output = state.get("final_output", "")

    # 落库 AI 回复
    ai_msg = await session_manager.add_message(
        db, session_id, "assistant", final_output,
        agent_type=state.get("requirements_complete", False) and "Pricing" or "SDR",
        intent_score=state.get("intent_score"),
        intent=state.get("intent", ""),
        suggestion=final_output,
    )

    quotation = state.get("quotation")
    compliance = state.get("compliance_result")

    return {
        "reply": final_output,
        "intent_score": state.get("intent_score"),
        "intent": state.get("intent", ""),
        "recommendation": state.get("recommendation", ""),
        "requirements": state.get("requirements", {}),
        "requirements_complete": state.get("requirements_complete", False),
        "quotation": quotation,
        "compliance": compliance,
        "next_step": state.get("next_step", "end"),
        "message_id": ai_msg.id,
    }


@router.post("/chat/send", response_model=ApiResponse)
async def send_message(req: ChatSendRequest, db: AsyncSession = Depends(get_db)):
    result = await _process(db, req.session_id, req.message)
    return ApiResponse(data=result)


@router.post("/chat/back-to-ai", response_model=ApiResponse)
async def back_to_ai(req: ChatSendRequest, db: AsyncSession = Depends(get_db)):
    """访客主动放弃人工，回到 AI 顾问模式（逃生通道）。"""
    sess = await session_manager.get_session(db, req.session_id)
    if sess is None:
        raise HTTPException(status_code=404, detail="会话不存在")
    if sess.owner_sales_id is not None:
        await _release_to_ai(db, sess, "已为您切换回 AI 顾问服务。")
    else:
        # 只是挂了转人工没人接：直接恢复 active，交给 AI
        sess.status = "active"
    await db.commit()
    return ApiResponse(data={"status": sess.status, "owner_sales_id": sess.owner_sales_id})


@router.post("/chat/stream")
async def stream_message(req: ChatStreamRequest, db: AsyncSession = Depends(get_db)):
    """SSE 流式：先推 Agent 阶段，再推最终结果。"""

    async def event_gen():
        yield f"data: {json.dumps({'type': 'agent_step', 'content': '正在分析客户意图…'}, ensure_ascii=False)}\n\n"
        try:
            result = await _process(db, req.session_id, req.message)
        except HTTPException as e:
            yield f"data: {json.dumps({'type': 'error', 'content': e.detail}, ensure_ascii=False)}\n\n"
            return
        if result.get("quotation"):
            yield f"data: {json.dumps({'type': 'agent_step', 'content': '正在计算报价…'}, ensure_ascii=False)}\n\n"
        if result.get("compliance"):
            yield f"data: {json.dumps({'type': 'agent_step', 'content': '正在质检合规…'}, ensure_ascii=False)}\n\n"
        yield f"data: {json.dumps({'type': 'final', 'content': result}, ensure_ascii=False)}\n\n"

    return StreamingResponse(event_gen(), media_type="text/event-stream")


@router.post("/quotation/{quotation_id}/accept", response_model=ApiResponse)
async def accept_quotation(quotation_id: int, db: AsyncSession = Depends(get_db)):
    """访客点击「接受报价」→ 报价状态改为 accepted。"""
    q = await db.get(Quotation, quotation_id)
    if q is None:
        raise HTTPException(status_code=404, detail="报价不存在")
    q.status = "accepted"
    await db.commit()
    return ApiResponse(data={"id": q.id, "status": "accepted", "final_price": q.final_price})


@router.get("/chat/history", response_model=ApiResponse)
async def history(session_id: int, limit: int = 20, db: AsyncSession = Depends(get_db)):
    msgs = await session_manager.get_history(db, session_id, limit=limit)
    sess = await db.get(Session, session_id)
    return ApiResponse(data={
        "messages": _history_to_dicts(msgs),
        # 会话状态一并返回，供访客端判断「是否已有人工接手」
        "session": {"id": sess.id, "status": sess.status, "owner_sales_id": sess.owner_sales_id} if sess else None,
    })
