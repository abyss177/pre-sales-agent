"""报表生成任务（结构预留，本地异步函数；接 Celery 时包成 beat 任务）。"""
from app.utils import logger

log = logger.get_logger(__name__)


async def generate_daily_report() -> dict:
    """生成日报数据（占位，可扩展）。"""
    log.info("生成日报")
    return {"report_type": "daily", "generated": True}


async def generate_weekly_report() -> dict:
    log.info("生成周报")
    return {"report_type": "weekly", "generated": True}


async def check_anomaly() -> list[dict]:
    """每小时异常检测（占位）。"""
    return []
