"""Native tools of the AI core for the business modules (the modules themselves hold no AI code).

Each file here is named after a module and has `register_tools()`; it is loaded only when that module is
installed. Every other module is reached without any file here, through the gateway (module 140), which discovers
its routes, fields and actions. A file is added here only for a shortcut the generic gateway cannot give.
"""
from __future__ import annotations

import importlib
import logging

from django.apps import apps

log = logging.getLogger(__name__)

MODULES = ("calendar", "helpdesk", "hr", "maintenance", "notifications", "office", "public_tenders", "tasks")


def register_all() -> None:
    for name in MODULES:
        if not apps.is_installed(f"modules.{name}"):
            continue
        try:
            importlib.import_module(f"{__name__}.{name}").register_tools()
        except Exception:  # noqa: BLE001 — one module's tools never break the assistant
            log.exception("AI tools of module %s not registered", name)
