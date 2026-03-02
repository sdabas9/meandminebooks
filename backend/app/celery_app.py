import asyncio

from celery import Celery
from celery.signals import worker_init

from app.config import settings

celery_app = Celery(
    "meandminebooks",
    broker=settings.redis_url,
    backend=settings.redis_url,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)

celery_app.autodiscover_tasks(["app.tasks"])


@worker_init.connect
def on_worker_init(**kwargs):
    from app.config_db import load_config_into_env
    loop = asyncio.new_event_loop()
    loop.run_until_complete(load_config_into_env())
    loop.close()
