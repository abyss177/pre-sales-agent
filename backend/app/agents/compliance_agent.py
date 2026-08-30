"""Compliance Agent：前置质检（先审后发）。PASS/WARN/BLOCK 三级。"""
import random

from sqlalchemy import select

from app.agents.base import BaseAgent
from app.models.db_models import BlockWord, ComplianceRecord
from app.utils import logger

log = logger.get_logger(__name__)

# 内置违禁词（DB 的 block_words 表为权威词库，这里作默认兜底）
BUILTIN_WORDS = {
    "absolute": ["唯一", "最好", "100%", "绝对", "保证", "最牛", "第一", "百分之百", "最优质", "全国领先"],
    "competitive": ["比他们强", "不如我们", "他们不行", "吊打", "碾压", "竞品不行", "别家用我们"],
    "promise": ["保证赚", "确保翻倍", "包你满意", "稳赚", "一定有效", "百分百有效", "保证盈利"],
}

FALLBACK_TPL = {
    "absolute": "关于您的问题，我建议我们安排专业顾问为您详细解答，您看方便留个联系方式吗？",
    "competitive": "我们专注于自身产品的价值，相信能为贵司带来帮助。建议我们安排一次演示，您亲自体验。",
    "promise": "具体效果因使用深度而异，我们可以为您安排案例分享，让您了解真实客户的使用情况。",
    "price": "抱歉，我需要重新核算一下，马上为您更新报价。",
    "privacy": "为了您的账户安全，请勿在聊天中提供身份证、银行卡等敏感信息，您可以联系人工顾问线下处理。",
    "general": "这个问题我需要确认一下，稍后给您准确答复。",
}


class ComplianceAgent(BaseAgent):
    name = "Compliance"

    async def process(self, state: dict) -> dict:
        text = state.get("final_output") or ""
        quotation = state.get("quotation")
        checks: list[dict] = []
        verdict = "PASS"
        blocked_categories: list[str] = []
        matched_words: list[str] = []

        # 1. 价格准确性
        if quotation:
            expect = round(quotation["subtotal"] * quotation["discount_rate"], 2)
            ok = abs(expect - quotation["final_price"]) < 0.01
            checks.append({
                "check_type": "price_accuracy", "passed": ok,
                "detail": "折后价计算正确" if ok else f"折后价错误：应为 {expect}，实为 {quotation['final_price']}",
            })
            if not ok:
                verdict = "BLOCK"
                blocked_categories.append("price")

        # 2. 词库检测（DB + 内置）
        db_words = await self._load_db_words()
        for category, words in db_words.items():
            for w in words:
                if w and w in text:
                    checks.append({
                        "check_type": "forbidden_words", "passed": False,
                        "detail": f"检测到{'违禁词/承诺/贬损'}: '{w}'", "matched_word": w,
                    })
                    matched_words.append(w)
                    verdict = "BLOCK"
                    blocked_categories.append(category)
                    break

        # 3. 隐私
        for w in ["身份证", "银行卡", "验证码", "密码"]:
            if w in text:
                checks.append({"check_type": "privacy", "passed": False, "detail": f"索要敏感信息 '{w}'"})
                verdict = "BLOCK"
                blocked_categories.append("privacy")
                break

        # 4. 语气（WARN 级）：生硬/不耐烦关键词
        for w in ["自己看", "别问了", "烦", "不懂别", "再说一遍"]:
            if w in text:
                checks.append({"check_type": "tone", "passed": False, "detail": f"语气生硬 '{w}'"})
                if verdict == "PASS":
                    verdict = "WARN"
                break

        # 5. 逻辑一致性（WARN 级）：报价人数与需求人数不符
        if quotation and state.get("requirements", {}).get("headcount"):
            req_hc = int(state["requirements"]["headcount"])
            if quotation["headcount"] != req_hc:
                checks.append({
                    "check_type": "logic", "passed": False,
                    "detail": f"报价人数 {quotation['headcount']} 与需求人数 {req_hc} 不一致",
                })
                if verdict == "PASS":
                    verdict = "WARN"

        # 组装
        final_output = text
        block_reason = ""
        if verdict == "BLOCK":
            block_reason = f"检测到违规内容：{'、'.join(matched_words) or '价格计算错误'}"
            category = blocked_categories[0] if blocked_categories else "general"
            final_output = FALLBACK_TPL.get(category, FALLBACK_TPL["general"])

        compliance_score = 100 if verdict == "PASS" else (60 if verdict == "WARN" else 20)

        result = {
            "verdict": verdict,
            "checks": checks,
            "block_reason": block_reason,
            "final_output": final_output,
            "compliance_score": compliance_score,
        }

        # 写质检记录
        await self._save_record(state, result, matched_words)

        return {
            "compliance_result": result,
            "final_output": final_output,
            "next_step": "output",
        }

    async def _load_db_words(self) -> dict[str, list[str]]:
        rows = await self.db.scalars(select(BlockWord).where(BlockWord.is_active.is_(True)))
        grouped: dict[str, list[str]] = {
            "absolute": [], "competitive": [], "promise": [],
        }
        for r in rows:
            grouped.setdefault(r.category, []).append(r.word)
        for cat, words in BUILTIN_WORDS.items():
            grouped[cat].extend(w for w in words if w not in grouped[cat])
        return grouped

    async def _save_record(self, state: dict, result: dict, matched: list[str]) -> None:
        rec = ComplianceRecord(
            session_id=self.session_id,
            message_id=state.get("message_id"),
            verdict=result["verdict"],
            check_detail=result["block_reason"] or "PASS",
            matched_word="、".join(matched),
            action="blocked" if result["verdict"] == "BLOCK" else "taken",
        )
        self.db.add(rec)
        await self.db.commit()
