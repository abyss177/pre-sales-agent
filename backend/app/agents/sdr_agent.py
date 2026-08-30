"""SDR Agent：探需 + 推荐。3 轮内完成需求采集，超限走兜底话术。"""
import json

from app.agents.base import BaseAgent
from app.config.settings import get_settings
from app.core import knowledge_base
from app.core.intent_classifier import classify
from app.services import llm_service
from app.utils import logger

settings = get_settings()
log = logger.get_logger(__name__)

FIELD_LABELS = {
    "industry": "行业", "headcount": "公司人数", "pain_point": "核心痛点",
    "budget_range": "预算区间", "decision_role": "决策角色", "integration_needs": "对接需求",
}


def format_history(history: list) -> str:
    """把历史消息格式化成文本。history 元素可能是 dict 或 ORM 对象，两种都兼容。"""
    lines = []
    for m in history:
        role = "客户" if m.get("role") in ("user", "human") else "客服"
        content = m.get("content", "")[:200]
        lines.append(f"{role}: {content}")
    return "\n".join(lines)


class SDRAgent(BaseAgent):
    name = "SDR"

    def __init__(self, db, session_id):
        super().__init__(db, session_id)

    async def process(self, state: dict) -> dict:
        user_input = state.get("user_input", "")
        history = state.get("history", [])
        rounds = state.get("rounds", 0)

        # 意图分类（规则兜底）
        intent = classify(user_input)

        # 检索知识库（回答有据可依）
        kb_hits = []
        try:
            kb_hits = await knowledge_base.search(self.db, user_input, top_k=3)
        except Exception as e:
            log.warning(f"知识库检索失败: {e}")

        history_text = format_history(history)

        # 已有需求（跨轮累积）
        prev_req = state.get("requirements") or {}
        prev_req_json = json.dumps(prev_req, ensure_ascii=False)

        prompt = f"""你是云启科技的售前顾问「云启智能顾问」。你的任务是采集客户需求并给出初步推荐。

对话历史：
{history_text or "（无）"}

客户最新消息：{user_input}

已有需求（可能为空，JSON）：{prev_req_json}

知识库检索到的产品信息（可作依据）：
{json.dumps(kb_hits[:3], ensure_ascii=False) if kb_hits else "（无检索结果，不要编造产品功能）"}

规则：
1. 本轮要么继续追问缺失字段，要么给出推荐。不要重复问已经采集到的字段。
2. 需求字段集合：industry(行业:电商/制造业/金融/教育/医疗/其他)、headcount(人数,数字)、pain_point(痛点)、budget_range(预算区间)、decision_role(决策角色:executor/approver/influencer)、integration_needs(对接需求数组)。
3. 推荐产品只从知识库有依据的产品里选，没有依据就推荐通用版本或询问规模。
4. 判断需求是否已完整（至少 industry + headcount + 一个其余字段）。

只输出一个 JSON 对象：
{{
  "reply": "给客户的中文回复（自然、专业、简短，一问一答）",
  "requirements": {{...完整的需求字段，已采集的保留，新增的补充...}},
  "requirements_complete": true或false,
  "recommended_product": "推荐产品名或空",
  "recommend_reasons": ["理由1", "理由2"],
  "intent_score": 0到100的数字,
  "user_emotion": "positive/neutral/negative/urgent"
}}"""

        result = await llm_service.chat_with_json(prompt)

        # LLM 失败兜底：规则生成回复
        if result is None:
            result = self._fallback_reply(user_input, intent, prev_req)

        # 合并需求
        req = dict(prev_req)
        new_req = result.get("requirements") or {}
        for k, v in new_req.items():
            if v not in (None, "", [], {}):
                req[k] = v

        # 意向分：LLM 分数 + 规则兜底
        intent_score = int(result.get("intent_score", 50))
        intent_score = max(0, min(100, intent_score + intent.score_bonus))

        complete = bool(result.get("requirements_complete"))
        # 超轮数强制收尾
        if rounds >= settings.SDR_MAX_ROUNDS and not complete:
            return {
                "final_output": f"为给您精准报价，请补充：{'、'.join(self._missing_fields(req))}。也可以点击转人工，由顾问为您服务。",
                "requirements": req,
                "intent_score": intent_score,
                "next_step": "end",
                "requirements_complete": False,
            }

        if complete:
            recommendation = result.get("recommended_product", "")
            reasons = result.get("recommend_reasons", [])
            next_step = "transfer_human" if intent_score > settings.INTENT_TRANSFER_THRESHOLD else "pricing"
            return {
                "final_output": result.get("reply", ""),
                "requirements": req,
                "recommendation": recommendation,
                "recommend_reasons": reasons,
                "intent_score": intent_score,
                "user_emotion": result.get("user_emotion", "neutral"),
                "next_step": next_step,
                "requirements_complete": True,
            }

        return {
            "final_output": result.get("reply", "您方便再补充一些信息吗？我好为您精准推荐。"),
            "requirements": req,
            "intent_score": intent_score,
            "next_step": "wait_user",  # 需求不完整 → 等用户下一条消息，不内部循环
            "requirements_complete": False,
        }

    def _missing_fields(self, req: dict) -> list[str]:
        miss = []
        for key, label in FIELD_LABELS.items():
            if key in ("integration_needs",):
                continue
            if not req.get(key):
                miss.append(label)
        return miss or ["预算区间"]

    def _fallback_reply(self, user_input: str, intent, prev_req: dict) -> dict:
        """LLM 不可用时的规则兜底。"""
        req = dict(prev_req)
        reply = "感谢您的咨询！请问贵公司属于哪个行业？大概多少人？我好为您推荐合适的产品。"
        if not req.get("industry"):
            reply = "感谢您的咨询！请问贵公司属于哪个行业（如电商、制造业）？大概多少人？"
        elif not req.get("headcount"):
            reply = "明白了，贵公司的预算是多少范围？主要想解决什么问题？"
        else:
            reply = f"已了解您{req.get('headcount','')}人、{req.get('industry','')}行业的需求。请问目前最大的痛点是哪方面？我可以给您推荐产品。"
        return {
            "reply": reply,
            "requirements": req,
            "requirements_complete": False,
            "intent_score": 50,
            "user_emotion": "neutral",
        }
