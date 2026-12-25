"""Celery tasks of module 1 (used when a broker is configured)."""
from celery import shared_task


@shared_task(name="omni.storage.replicate_copies", acks_late=True)
def replicate_copies(ids: list[int]) -> int:
    from omni.storage.replication import replicate
    return replicate(ids)
