"""Scheduled tasks from the manifests: Celery beat schedule, run_command, cron lines."""
from __future__ import annotations

from io import StringIO

import pytest
from django.core.management import call_command

from omni.celery import run_command
from omni.registry.manifest import ManifestError, parse_manifest
from omni.scheduler import beat_schedule, jobs


def test_jobs_come_from_the_manifests():
    found = {(j.module, j.command, j.schedule) for j in jobs()}
    assert ("notifications", "notifications_purge", "0 3 * * *") in found
    assert ("calendar", "calendar_anonymise", "30 2 * * *") in found
    assert ("api", "webhooks_retry", "*/5 * * * *") in found


def test_beat_schedule_uses_crontab():
    schedule = beat_schedule()
    entry = schedule["api.webhooks_retry"]
    assert entry["task"] == "omni.run_command" and entry["args"] == ("webhooks_retry",)
    assert entry["schedule"].minute == set(range(0, 60, 5))


@pytest.mark.django_db
def test_run_command_runs_declared_commands_only():
    assert "deleted" in run_command.delay("notifications_purge").get()
    with pytest.raises(ValueError):
        run_command.delay("flush").get()


def test_cron_lines():
    out = StringIO()
    call_command("omni_schedule", stdout=out)
    assert "*/5 * * * *" in out.getvalue() and "manage.py webhooks_retry" in out.getvalue()


def test_manifest_rejects_incomplete_jobs():
    base = {"name": "x", "kind": "module", "version": "0.1.0"}
    with pytest.raises(ManifestError):
        parse_manifest({**base, "scheduled_tasks": [{"name": "a", "schedule": "* * * * *"}]})
    with pytest.raises(ManifestError):
        parse_manifest({**base, "scheduled_tasks": [{"name": "a", "command": "b", "schedule": "daily"}]})
