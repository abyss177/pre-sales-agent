"""报价管理接口：价格表 / 活动 / 报价记录。"""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, require_roles
from app.models.db_models import PriceConfig, PromotionConfig, Quotation, User
from app.models.schemas import ApiResponse

router = APIRouter(prefix="/api/v1/admin/pricing", tags=["pricing"])


@router.get("/config", response_model=ApiResponse)
async def get_config(db: AsyncSession = Depends(get_db), _: User = Depends(require_roles("admin", "ops", "manager"))):
    rows = await db.scalars(select(PriceConfig))
    return ApiResponse(data={"config": [
        {"id": p.id, "product_code": p.product_code, "product_name": p.product_name,
         "base_price": p.base_price, "is_active": p.is_active}
        for p in rows
    ]})


@router.put("/config", response_model=ApiResponse)
async def update_config(payload: dict, db: AsyncSession = Depends(get_db),
                        _: User = Depends(require_roles("admin", "ops", "manager"))):
    cfg = await db.get(PriceConfig, payload.get("id"))
    if cfg is None:
        raise HTTPException(status_code=404, detail="价格项不存在")
    if "base_price" in payload:
        cfg.base_price = float(payload["base_price"])
    if "product_name" in payload:
        cfg.product_name = payload["product_name"]
    await db.commit()
    return ApiResponse(data={"updated": True})


@router.get("/discount-rules", response_model=ApiResponse)
async def discount_rules(_: User = Depends(require_roles("admin", "ops", "manager"))):
    return ApiResponse(data={"rules": [
        {"condition": "headcount < 50", "discount": 1.0, "label": "无折扣"},
        {"condition": "50 ≤ headcount < 100", "discount": 0.9, "label": "9折"},
        {"condition": "100 ≤ headcount < 500", "discount": 0.85, "label": "85折"},
        {"condition": "headcount ≥ 500", "discount": 0.8, "label": "8折"},
        {"condition": "金融行业且 >100人", "discount": 0.95, "label": "额外95折"},
    ]})


@router.get("/promotions", response_model=ApiResponse)
async def list_promotions(db: AsyncSession = Depends(get_db),
                          _: User = Depends(require_roles("admin", "ops", "manager"))):
    rows = await db.scalars(select(PromotionConfig).order_by(PromotionConfig.id.desc()))
    return ApiResponse(data={"promotions": [
        {"id": p.id, "name": p.name, "product_code": p.product_code, "discount_extra": p.discount_extra,
         "gift_description": p.gift_description, "valid_from": p.valid_from, "valid_to": p.valid_to}
        for p in rows
    ]})


def _coerce_dt(v):
    """把 ISO/文本日期转成 datetime；空值返回 None。"""
    if v in (None, ""):
        return None
    if isinstance(v, str):
        return datetime.fromisoformat(v.replace("Z", "+00:00"))
    return v


@router.post("/promotions", response_model=ApiResponse)
async def create_promotion(p: dict, db: AsyncSession = Depends(get_db),
                           _: User = Depends(require_roles("admin", "ops", "manager"))):
    promo = PromotionConfig(
        name=p["name"], product_code=p.get("product_code", ""),
        discount_extra=float(p.get("discount_extra", 1.0)),
        gift_description=p.get("gift_description", ""),
        valid_from=_coerce_dt(p.get("valid_from")), valid_to=_coerce_dt(p.get("valid_to")),
    )
    db.add(promo)
    await db.commit()
    return ApiResponse(data={"id": promo.id})


@router.delete("/promotions/{promo_id}", response_model=ApiResponse)
async def delete_promotion(promo_id: int, db: AsyncSession = Depends(get_db),
                           _: User = Depends(require_roles("admin", "ops", "manager"))):
    promo = await db.get(PromotionConfig, promo_id)
    if promo:
        await db.delete(promo)
        await db.commit()
    return ApiResponse(data={"deleted": True})


@router.get("/quotations", response_model=ApiResponse)
async def list_quotations(db: AsyncSession = Depends(get_db),
                          _: User = Depends(require_roles("ops", "admin", "manager"))):
    rows = await db.scalars(select(Quotation).order_by(Quotation.id.desc()).limit(200))
    return ApiResponse(data={"quotations": [
        {"id": q.id, "session_id": q.session_id, "product": q.product,
         "original_price": q.original_price, "discount_rate": q.discount_rate,
         "final_price": q.final_price, "status": q.status, "created_at": q.created_at}
        for q in rows
    ]})


@router.put("/quotations/{quotation_id}/status", response_model=ApiResponse)
async def update_quotation_status(
    quotation_id: int, body: dict, db: AsyncSession = Depends(get_db),
    user: User = Depends(require_roles("admin", "ops", "manager")),
):
    """管理后台手动改报价状态（sent/accepted/rejected/expired），记录审批人。"""
    q = await db.get(Quotation, quotation_id)
    if q is None:
        raise HTTPException(status_code=404, detail="报价不存在")
    status = body.get("status")
    if status not in ("sent", "accepted", "rejected", "expired"):
        raise HTTPException(status_code=400, detail="状态不合法")
    q.status = status
    q.approved_by = user.id
    await db.commit()
    return ApiResponse(data={"id": q.id, "status": q.status})
