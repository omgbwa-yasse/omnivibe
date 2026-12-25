"""Scheduled tasks declared by the modules (`scheduled_tasks:` in omni_manifest.yaml).

Each entry names a management command and a cron schedule. With Celery (REDIS_URL set), beat runs
them through the `omni.run_command` task; without it, `python manage.py omni_schedule` lists the
cron lines to install on the server.
"""
from __future__ import annotations

from dataclasses import dataclass

from django.conf import settings


@dataclass(frozen=True)
class Job:
    module: str
    name: str
    command: str
    schedule: str          # "minute hour day-of-month month day-of-week"


def jobs() -> list[Job]:
    graph = settings.OMNI_GRAPH
    out = []
    for module in settings.OMNI_MODULES:
        for job in graph.manifests[module].scheduled_tasks:
            out.append(Job(module, job["name"], job["command"], str(job["schedule"])))
    return out


def beat_schedule() -> dict:
    from celery.schedules import crontab
    schedule = {}
    for job in jobs():
        minute, hour, dom, month, dow = job.schedule.split()
        schedule[f"{job.module}.{job.name}"] = {
            "task": "omni.run_command", "args": (job.command,),
            "schedule": crontab(minute=minute, hour=hour, day_of_month=dom, month_of_year=month, day_of_week=dow)}
    return schedule
