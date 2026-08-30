"""Celery 入口（预留）：安装 redis + celery 后启用。

from celery import Celery
app = Celery("crm_agent", broker="redis://localhost:6379/1")
app.conf.beat_schedule = {...}
"""
