"""Celery tasks of module 7 (used when a broker is configured; see webhooks._send_later)."""
from celery import shared_task


@shared_task(name="omni.api.deliver_webhooks", acks_late=True)
def deliver_webhooks(ids: list[str]) -> None:
    from .models import Delivery
    from .webhooks import deliver
    for d in Delivery.objects.filter(pk__in=ids).select_related("webhook"):
        deliver(d)
