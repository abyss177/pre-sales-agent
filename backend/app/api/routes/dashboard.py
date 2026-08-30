"""看板数据接口：统计 / 漏斗 / 预警。"""
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, require_roles
from app.models.db_models import ComplianceRecord, Lead, Message, Quotation, Session, User
from app.models.schemas import ApiResponse

router = APIRouter(prefix="/api/v1/admin/dashboard", tags=["dashboard"])


@router.get("/stats", response_model=ApiResponse)
async def stats(db: AsyncSession = Depends(get_db), _: User = Depends(require_roles("sales", "manager", "admin", "ops", "qa"))):
    today = datetime.utcnow().date()
    day_start = datetime(today.year, today.month, today.day)
    sessions_today = await db.scalar(select(func.count(Session.id)).where(Session.start_time >= day_start))
    leads = await db.scalar(select(func.count(Lead.id)).where(Lead.intent_score >= 70))
    quotes = await db.scalar(select(func.count(Quotation.id)))
    deals = await db.scalar(select(func.count(Quotation.id)).where(Quotation.status == "accepted"))
    return ApiResponse(data={
        "today_visits": sessions_today or 0,
        "leads": leads or 0,
        "quotes": quotes or 0,
        "deals": deals or 0,
    })


@router.get("/funnel", response_model=ApiResponse)
async def funnel(db: AsyncSession = Depends(get_db), _: User = Depends(require_roles("sales", "manager", "admin", "ops", "qa"))):
    visitors = await db.scalar(select(func.count(Session.id)))
    leads = await db.scalar(select(func.count(Lead.id)))
    quotes = await db.scalar(select(func.count(Quotation.id)))
    deals = await db.scalar(select(func.count(Quotation.id)).where(Quotation.status == "accepted"))
    visitors = visitors or 0
    return ApiResponse(data={
        "funnel": [
            {"stage": "访客", "count": visitors, "rate": 1.0},
            {"stage": "线索", "count": leads or 0, "rate": round((leads or 0) / visitors, 3) if visitors else 0},
            {"stage": "报价", "count": quotes or 0, "rate": round((quotes or 0) / (leads or 1), 3)},
            {"stage": "成交", "count": deals or 0, "rate": round((deals or 0) / (quotes or 1), 3)},
        ]
    })


@router.get("/alerts", response_model=ApiResponse)
async def alerts(db: AsyncSession = Depends(get_db), user: User = Depends(require_roles("sales", "manager", "admin", "ops", "qa"))):
    today = datetime.utcnow().date()
    day_start = datetime(today.year, today.month, today.day)
    blocked = await db.scalar(select(func.count(ComplianceRecord.id)).where(
        ComplianceRecord.verdict == "BLOCK", ComplianceRecord.created_at >= day_start
    ))
    alerts_list = []
    if blocked and blocked > 5:
        alerts_list.append({"level": "warning", "title": "今日质检拦截较多",
                            "detail": f"今日已拦截 {blocked} 条违规消息，建议核查话术"})
    stale = await db.scalars(select(Session).where(
        Session.status == "transferred", Session.owner_sales_id.is_(None)
    ))
    stale = list(stale)[:5]
    for s in stale:
        alerts_list.append({"level": "info", "title": f"会话 #{s.id} 待接手",
                            "detail": "已转人工，尚无销售接手"})
    # 我接手的会话、客户最后一条消息未收到人工回复 → 提醒跟进（最新会话优先）
    owned = await db.scalars(select(Session).where(
        Session.owner_sales_id == user.id, Session.status == "active"
    ).order_by(Session.id.desc()).limit(6))
    for s in list(owned):
        last = await db.scalar(
            select(Message).where(Message.session_id == s.id).order_by(Message.id.desc()).limit(1)
        )
        if last is not None and last.role == "user":
            alerts_list.append({
                "level": "info", "title": f"会话 #{s.id} 客户有新消息待回复",
                "detail": (last.content or "")[:40],
            })
    return ApiResponse(data={"alerts": alerts_list[:10]})
