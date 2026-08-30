"""向量化服务：OpenAI 兼容 /embeddings 接口。失败返回 None（上层走关键词兜底）。"""
import re

from app.config.settings import get_settings
from app.services.llm_service import get_client
from app.utils import logger

settings = get_settings()
log = logger.get_logger(__name__)


async def get_embedding(text: str) -> list[float] | None:
    try:
        resp = await get_client().embeddings.create(
            model=settings.EMBEDDING_MODEL, input=text[:8000]
        )
        return resp.data[0].embedding
    except Exception as e:
        log.warning(f"Embedding 调用失败（走关键词兜底）: {e}")
        return None


async def get_embeddings_batch(texts: list[str], batch_size: int = 50) -> list[list[float]] | None:
    result: list[list[float]] = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i:i + batch_size]
        try:
            resp = await get_client().embeddings.create(
                model=settings.EMBEDDING_MODEL, input=[t[:8000] for t in batch]
            )
            result.extend([d.embedding for d in resp.data])
        except Exception as e:
            log.warning(f"批量 Embedding 失败: {e}")
            return None
    return result


def tokenize(text: str) -> list[str]:
    """简易中文分词：切出 2-4 字词 + 英文词，用于关键词兜底检索。"""
    text = text.lower()
    # 英文/数字词
    words = re.findall(r"[a-z0-9]+", text)
    # 中文：2~4 字滑动窗口
    cjk = re.findall(r"[一-鿿]+", text)
    for seg in cjk:
        n = len(seg)
        for size in (4, 3, 2):
            for i in range(n - size + 1):
                words.append(seg[i:i + size])
    return [w for w in words if len(w) >= 2]
