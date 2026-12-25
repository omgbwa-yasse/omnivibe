"""Idempotent defaults of module 15 (T11): the « general » public channel and the unit channels."""

from .models import Channel


def install(entity) -> int:
    from . import services as s
    n = 0
    _c, made = Channel.objects.get_or_create(entity=entity, kind="public", name="general",
                                             defaults={"topic": "Échanges de toute l'entité"})
    n += int(made)
    n += s.sync_unit_channels(entity.pk)["channels"]
    return n
