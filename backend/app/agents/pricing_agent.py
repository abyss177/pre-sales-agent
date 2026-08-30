"""Pricing Agent：算价 + 解释。算价走规则引擎（不依赖 LLM），解释文案走 LLM。"""
from app.agents.base import BaseAgent
from app.core import pricing_engine
from app.services import llm_service
from app.utils import logger

log = logger.get_logger(__name__)

INDUSTRY_PRODUCT = {
    "电商": "ecommerce",
    "金融": "enterprise", "制造": "enterprise",
}
# 兜底映射
DEFAULT_PRODUCT = "basic"


class PricingAgent(BaseAgent):
    name = "Pricing"

    async def process(self, state: dict) -> dict:
        req = state.get("requirements") or {}
        industry = str(req.get("industry", "")).strip()
        headcount = int(req.get("headcount") or 0)

        # 匹配产品版本
        product_code = INDUSTRY_PRODUCT.get(industry, DEFAULT_PRODUCT)

        quotation = await pricing_engine.calculate_price(
            self.db, product_code=product_code, headcount=headcount, industry=industry
        )
        if quotation is None:
            return {
                "final_output": "抱歉，暂时无法为您生成报价，建议转人工顾问为您定制方案。",
                "next_step": "transfer_human",
            }

        # LLM 生成解释文案（失败用模板）
        explanation = await self._build_explanation(quotation, industry, headcount)
        quotation["explanation_text"] = explanation

        reply = (
            f"{explanation}\n\n"
            f"**{quotation['product']}**：{quotation['headcount']}人 × ¥{quotation['price_per_user']:,.0f}"
            f"{'，' + quotation['discount_reason'] if quotation['discount_reason'] else ''}"
            f" = **¥{quotation['final_price']:,.0f}/年**"
            f"{'，赠：' + '、'.join(quotation['promotions']) if quotation['promotions'] else ''}。"
            f"\n有效期至 {quotation['valid_until']}。需要我为您确认并预约演示吗？"
        )

        # 写报价记录
        from app.models.db_models import Quotation
        q = Quotation(
            session_id=self.session_id, product=quotation["product"],
            original_price=quotation["subtotal"], discount_rate=quotation["discount_rate"],
            final_price=quotation["final_price"], promotion="、".join(quotation["promotions"]),
            status="sent", detail=quotation,
        )
        self.db.add(q)
        await self.db.commit()
        await self.db.refresh(q)
        quotation["id"] = q.id  # 把报价记录 id 带回去，前端「接受报价」要用

        return {
            "final_output": reply,
            "quotation": quotation,
            "next_step": "compliance",
        }

    async def _build_explanation(self, quotation: dict, industry: str, headcount: int) -> str:
        prompt = (
            f"用一句话解释这个报价为什么合适（面向企业客户，专业简洁）：\n"
            f"客户：{industry}行业 {headcount}人。\n"
            f"推荐 {quotation['product']}，{quotation['headcount']}人 × ¥{quotation['price_per_user']:,.0f}/人/年"
            f"，{quotation['discount_reason']}，最终 ¥{quotation['final_price']:,.0f}/年。"
        )
        text = await llm_service.chat(prompt, temperature=0.3)
        if text:
            return text.strip()
        return (
            f"基于您{quotation['headcount']}人{industry or ''}团队的需求，为您推荐{quotation['product']}"
            f"（{quotation['headcount']}人×¥{quotation['price_per_user']:,.0f}/人/年，"
            f"{quotation['discount_reason']}）。"
        )
