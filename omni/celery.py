"""Celery application of Omni (worker: `celery -A omni worker`, scheduler: `celery -A omni beat`).

The broker is REDIS_URL. Without it, tasks run inline (CELERY_TASK_ALWAYS_EAGER) so a single
server, the tests and development need no Redis.
"""
from __future__ import annotations

import logging
import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "omni.settings")

app = Celery("omni")
app.config_from_object("django.conf:settings", namespace="CELERY")
logger = logging.getLogger("omni.scheduler")


@app.on_after_finalize.connect
def _schedule(sender, **kwargs):
    from omni.scheduler import beat_schedule
    sender.conf.beat_schedule = beat_schedule()


@app.task(name="omni.run_command", acks_late=True)
def run_command(command: str, *args: str) -> str:
    """Run a management command declared in a manifest (only those: no arbitrary command)."""
    from io import StringIO

    from django.core.management import call_command

    from omni.scheduler import jobs
    if command not in {j.command for j in jobs()}:
        raise ValueError(f"command not declared in a manifest: {command}")
    out = StringIO()
    call_command(command, *args, stdout=out)
    logger.info("scheduled %s: %s", command, out.getvalue().strip())
    return out.getvalue()


app.autodiscover_tasks()
