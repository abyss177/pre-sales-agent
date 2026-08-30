"""会话管理：创建/获取/消息读写/转人工。"""
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db_models import Message, Session


async def create_session(db: AsyncSession, visitor_id: str = "", source_page: str = "") -> Session:
    s = Session(visitor_id=visitor_id, source_page=source_page)
    db.add(s)
    await db.commit()
    await db.refresh(s)
    return s


async def get_session(db: AsyncSession, session_id: int) -> Session | None:
    return await db.get(Session, session_id)


async def close_session(db: AsyncSession, session_id: int, reason: str = "") -> None:
    await db.execute(update(Session).where(Session.id == session_id).values(
        status="closed", end_time=datetime.utcnow()
    ))
    await db.commit()


async def transfer_session(db: AsyncSession, session_id: int) -> None:
    await db.execute(update(Session).where(Session.id == session_id).values(status="transferred"))
    await db.commit()


async def add_message(
    db: AsyncSession,
    session_id: int,
    role: str,
    content: str,
    agent_type: str = "",
    intent_score: int | None = None,
    intent: str = "",
    suggestion: str = "",
    is_blocked: bool = False,
) -> Message:
    m = Message(
        session_id=session_id, role=role, content=content, agent_type=agent_type,
        intent_score=intent_score, intent=intent, suggestion=suggestion, is_blocked=is_blocked,
    )
    db.add(m)
    await db.commit()
    await db.refresh(m)
    return m


async def get_history(db: AsyncSession, session_id: int, limit: int = 20) -> list[Message]:
    rows = await db.scalars(
        select(Message).where(Message.session_id == session_id).order_by(Message.id.desc()).limit(limit)
    )
    return list(reversed(list(rows)))


async def get_last_message(db: AsyncSession, session_id: int) -> Message | None:
    """会话最后一条消息（用于判断人工是否长时间未回复）。"""
    return await db.scalar(
        select(Message).where(Message.session_id == session_id).order_by(Message.id.desc()).limit(1)
    )


async def get_last_human_message(db: AsyncSession, session_id: int) -> Message | None:
    """会话最后一条人工消息（判断人工是否已长时间沉默）。"""
    return await db.scalar(
        select(Message).where(Message.session_id == session_id, Message.role == "human")
        .order_by(Message.id.desc()).limit(1)
    )


async def count_rounds(db: AsyncSession, session_id: int) -> int:
    """已发生的用户-AI 交互轮数（按用户消息计数）。"""
    rows = await db.scalars(select(Message).where(
        Message.session_id == session_id, Message.role == "user"
    ))
    return len(list(rows))
