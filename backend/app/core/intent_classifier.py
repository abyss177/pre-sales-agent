"""意图分类：规则兜底（关键词），不依赖 LLM。"""
from dataclasses import dataclass

INTENT_KEYWORDS: dict[str, list[str]] = {
    "询价": ["多少钱", "价格", "报价", "优惠", "折扣", "费用", "收费", "预算"],
    "询问产品": ["有什么", "有哪些", "介绍", "功能", "版本", "产品", "了解", "怎么样"],
    "要演示": ["演示", "试用", "看看效果", "demo", "免费试用"],
    "投诉": ["投诉", "太差", "垃圾", "退款", "退钱", "难用", "不行", "问题"],
    "闲聊": ["你好", "在吗", "谢谢", "再见", "哈哈"],
    "比价": ["竞品", "对比", "跟其他", "别人家", "比一下", "性价比"],
}


@dataclass
class IntentResult:
    intent: str
    score_bonus: int = 0


def classify(message: str) -> IntentResult:
    """返回主意图 + 意向分加成（询价/比价加分，投诉转流失）。"""
    msg = message.lower()
    best = "询问产品"
    best_hit = 0
    bonus = 0

    for intent, keywords in INTENT_KEYWORDS.items():
        hit = sum(1 for kw in keywords if kw in msg)
        if hit > best_hit:
            best_hit = hit
            best = intent

    if best in ("询价", "比价"):
        bonus = 15
    elif best == "投诉":
        bonus = -20
    return IntentResult(intent=best, score_bonus=bonus)
