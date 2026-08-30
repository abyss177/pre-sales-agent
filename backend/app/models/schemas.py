"""Pydantic 模型：Agent 间通信 + 通用 API。"""
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field

# ---------- 统一响应 ----------
class ApiResponse(BaseModel):
    code: int = 0
    data: Any = None
    message: str = "ok"


# ---------- 认证 ----------
class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    token: str
    user: dict


# ---------- 会话 ----------
class SessionInitRequest(BaseModel):
    session_id: Optional[int] = None  # 访客刷新时带上旧会话 id，存在则复用
    visitor_page: str = ""
    visitor_ua: str = ""


class ChatSendRequest(BaseModel):
    session_id: int
    message: str = ""  # back-to-ai 等接口可能只传 session_id


class ChatStreamRequest(BaseModel):
    session_id: int
    message: str


# ---------- Agent 间通信 ----------
class AgentMessage(BaseModel):
    session_id: str
    message_id: str
    from_agent: str
    to_agent: str
    stage: str
    payload: dict = Field(default_factory=dict)
    metadata: dict = Field(default_factory=dict)


class SDRPayload(BaseModel):
    requirements: dict = Field(default_factory=dict)
    history_summary: str = ""
    recommended_product: str = ""
    recommend_reasons: list[str] = Field(default_factory=list)
    intent_score: int = 0
    user_emotion: str = "neutral"


class PricingPayload(BaseModel):
    product: str = ""
    price_per_user: float = 0
    headcount: int = 0
    subtotal: float = 0
    discount_rate: float = 1.0
    discount_reason: str = ""
    final_price: float = 0
    promotions: list[str] = Field(default_factory=list)
    price_breakdown: list[dict] = Field(default_factory=list)
    explanation_text: str = ""
    valid_until: str = ""


class CompliancePayload(BaseModel):
    verdict: str = "PASS"
    checks: list[dict] = Field(default_factory=list)
    block_reason: str = ""
    final_output: str = ""
    compliance_score: int = 100


# ---------- 知识库 ----------
class SearchRequest(BaseModel):
    query: str
    top_k: int = 5


# ---------- 用户管理 ----------
class UserCreate(BaseModel):
    username: str
    password: str
    name: str
    role: Literal["admin", "ops", "sales", "qa", "manager"]


class UserUpdate(BaseModel):
    name: Optional[str] = None
    role: Optional[Literal["admin", "ops", "sales", "qa", "manager"]] = None
    is_active: Optional[bool] = None
