from django.db.models.signals import post_delete
from django.dispatch import receiver
from django.utils import timezone

from modules.office import services as office
from modules.office.models import Document as Page
from modules.public_tenders import services as tenders
from modules.public_tenders.models import Bid, Piece
from modules.public_tenders.urls import R as RESOURCES

from . import services as s

office.SOURCES[s.PREFIX] = office.Source(level=s.level, publish=s.publish, origin=s.origin)
tenders.PIECE_FILES.append(s.files)
for r in RESOURCES:
    if r.model is Piece:
        r.actions["write_online"] = s.write_online
        r.action_states = {**(r.action_states or {}), "write_online": ("todo", "ready", "approved")}
    elif r.model is Bid:
        r.actions["open_prices"] = s.open_prices


def _forget(source: str) -> None:
    for page in Page.objects.filter(source=source):
        page.trashed_at = timezone.now()
        office.purge(page)


@receiver(post_delete, sender=Piece, dispatch_uid="public_tenders_office_piece")
def forget_piece(instance, **kw):
    _forget(f"{s.PREFIX}:piece:{instance.pk}")


@receiver(post_delete, sender=Bid, dispatch_uid="public_tenders_office_prices")
def forget_prices(instance, **kw):
    _forget(f"{s.PREFIX}:prices:{instance.pk}")
