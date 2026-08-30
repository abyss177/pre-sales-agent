"""全局配置：从环境变量读取，未设置时用开发默认值。"""
from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "AI 售前转化系统"
    version: str = "0.1.0"

    # LLM（OpenAI 兼容接口，可指 DeepSeek/中转站）
    OPENAI_API_KEY: str = ""
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    LLM_MODEL: str = "deepseek-v4-pro"
    LLM_TIMEOUT: int = 30
    LLM_TEMPERATURE: float = 0.3

    # 向量
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    CHROMA_PERSIST_DIR: str = "./chroma_db"

    # 数据库：开发默认 SQLite，生产设 PostgreSQL
    DATABASE_URL: str = "sqlite+aiosqlite:///./crm_agent.db"

    # 认证
    JWT_SECRET_KEY: str = "dev-secret-change-me"
    JWT_EXPIRE_HOURS: int = 24

    # CORS
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://localhost:5174",
        "http://localhost:3000",
    ]

    # Agent 参数
    SDR_MAX_ROUNDS: int = 3
    INTENT_TRANSFER_THRESHOLD: int = 70
    PRICING_MIN_DISCOUNT: float = 0.85
    COMPLIANCE_PRE_CHECK: bool = True
    # 人工接管后客户来消息，超过该分钟数人工未回复 → 自动交回 AI
    HUMAN_RESPONSE_TIMEOUT_MIN: int = 5

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    return Settings()
