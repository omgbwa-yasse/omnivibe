"""Voice of the assistant: its answers read aloud, in addition to the dictation already in the panel.

Nothing changes in the modules nor in the assistant: the panel asks GET /ai/voice?entity=… once, and reads the
answers with the speech synthesis of the browser (no sound leaves the device, no extra cost).

RG01 — offered only where the add-on is on for the entity.
RG02 — automatic reading is off by default (P01); a speaker button reads any answer on demand.
RG03 — links, code and mention markers are not read aloud (done by the panel).
"""
from __future__ import annotations

from django.http import JsonResponse

from omni.api import _auth
from omni.core.models import Entity
from omni.core.settings import get_setting


def config(entity_id: int) -> dict:
    entity = Entity.objects.filter(pk=entity_id).first()
    on = bool(entity and "ai_voice" in (entity.enabled_modules or []))
    return {
        "enabled": on,
        "auto_read": bool(get_setting("ai_voice", "auto_read", entity=entity_id)) if on else False,
        "rate": float(get_setting("ai_voice", "rate", entity=entity_id) or 1) if on else 1.0,
    }


def config_view(request):
    if denied := _auth(request):
        return denied
    raw = request.GET.get("entity", "")
    return JsonResponse(config(int(raw)) if raw.isdigit() else {"enabled": False})
