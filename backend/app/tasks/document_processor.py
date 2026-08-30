"""文档处理任务：解析→切块→向量化→入库。本地用 asyncio 直接跑；接 Celery 时把本函数包成 @app.task。"""
from app.core import knowledge_base
from app.models.db_models import async_session
from app.utils import logger

log = logger.get_logger(__name__)


async def process_document_task(doc_id: int) -> None:
    """独立数据库会话的后台任务入口（供 BackgroundTasks 调用）。"""
    async with async_session() as db:
        await knowledge_base.process_document(db, doc_id)
        log.info(f"文档处理完成: doc_id={doc_id}")
