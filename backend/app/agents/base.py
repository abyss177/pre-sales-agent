"""Agent 基类：统一接口。Agent 不直接操作数据库（经 state/会话上下文），内部可调用服务。"""
from abc import ABC, abstractmethod

from sqlalchemy.ext.asyncio import AsyncSession


class BaseAgent(ABC):
    name = "Base"

    def __init__(self, db: AsyncSession, session_id: int):
        self.db = db
        self.session_id = session_id

    @abstractmethod
    async def process(self, state: dict) -> dict:
        """接收 state，返回更新后的 state 字段（dict）。"""
        raise NotImplementedError

    def validate_input(self, state: dict) -> bool:
        return bool(state.get("user_input"))

    def get_agent_name(self) -> str:
        return self.name

    def get_timeout(self) -> int:
        return 30
