from celery import Celery

from app.core.config import settings


celery_app = Celery(
    "real_estate_listings",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.worker.tasks"]
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",

    timezone="Asia/Kolkata",
    enable_utc=True,

    task_track_started=True,
    broker_connection_retry_on_startup=True,

    result_expires=3600,

    worker_prefetch_multiplier=1,
    task_acks_late=True
)