"""报价规则引擎：纯规则硬算，不依赖 LLM。"""
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.settings import get_settings
from app.models.db_models import PriceConfig, PromotionConfig

settings = get_settings()


def discount_for_headcount(headcount: int, industry: str = "") -> tuple[float, str]:
    """按人数 + 行业返回折扣率。"""
    rate = 1.0
    reason = ""
    if headcount < 50:
        rate, reason = 1.0, "无折扣"
    elif headcount < 100:
        rate, reason = 0.9, "50-100人批量折扣"
    elif headcount < 500:
        rate, reason = 0.85, "100-500人批量折扣"
    else:
        rate, reason = 0.8, "500人以上批量折扣"
    if industry == "金融" and headcount > 100:
        rate *= 0.95
        reason = "金融行业专项折扣"
    return rate, reason


async def get_product_price(db: AsyncSession, product_code: str) -> PriceConfig | None:
    return await db.scalar(select(PriceConfig).where(
        PriceConfig.product_code == product_code, PriceConfig.is_active.is_(True)
    ))


async def get_active_promotions(db: AsyncSession, product_code: str) -> list[PromotionConfig]:
    now = datetime.utcnow()
    rows = await db.scalars(select(PromotionConfig).where(
        PromotionConfig.product_code == product_code,
        PromotionConfig.valid_from.is_(None) | (PromotionConfig.valid_from <= now),
        PromotionConfig.valid_to.is_(None) | (PromotionConfig.valid_to >= now),
    ))
    return list(rows)


async def calculate_price(
    db: AsyncSession,
    product_code: str,
    headcount: int,
    industry: str = "",
    qty_multiplier: float = 1.0,
) -> dict | None:
    """计算报价，返回报价单 dict，失败返回 None。"""
    product = await get_product_price(db, product_code)
    if product is None:
        return None

    base = product.base_price * qty_multiplier
    rate, reason = discount_for_headcount(headcount, industry)

    # 活动叠加
    promotions = await get_active_promotions(db, product_code)
    promo_texts: list[str] = []
    for p in promotions:
        rate *= p.discount_extra
        if p.gift_description:
            promo_texts.append(p.gift_description)

    # 最低折扣约束
    if rate < settings.PRICING_MIN_DISCOUNT:
        rate = settings.PRICING_MIN_DISCOUNT

    subtotal = round(base * headcount, 2)
    final = round(subtotal * rate, 2)

    breakdown = [
        {"item": f"{product.product_name} {headcount}人", "unit_price": base, "qty": headcount, "amount": subtotal},
    ]
    if rate < 1.0:
        breakdown.append({
            "item": f"折扣 {rate * 10:.1f}折", "unit_price": round(-subtotal * (1 - rate), 2),
            "qty": 1, "amount": round(-subtotal * (1 - rate), 2),
        })

    valid_until = (datetime.utcnow() + timedelta(days=7)).strftime("%Y-%m-%d")

    return {
        "product": product.product_name,
        "product_code": product_code,
        "price_per_user": base,
        "headcount": headcount,
        "subtotal": subtotal,
        "discount_rate": rate,
        "discount_reason": reason,
        "final_price": final,
        "promotions": promo_texts,
        "price_breakdown": breakdown,
        "explanation_text": "",
        "valid_until": valid_until,
    }
