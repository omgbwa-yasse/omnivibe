"""Reactions of module 148: score, totals, contract and alerts follow every write, whatever the screen."""
from django.db.models.signals import post_save

from . import services as s
from .models import (
    Acceptance,
    Amendment,
    Assessment,
    Bid,
    Notice,
    PriceLine,
    ServiceOrder,
)


def on(model, fn, only_new: bool = False) -> None:
    def react(sender, instance, created, **kw):
        if not kw.get("raw") and (created or not only_new):
            fn(instance, created)
    post_save.connect(react, sender=model, weak=False, dispatch_uid=f"public_tenders.{model.__name__}")


on(Notice, lambda n, c: s.announce(n), only_new=True)
on(Bid, lambda b, c: s.on_bid_created(b), only_new=True)
on(Assessment, lambda a, c: s.score_bid(a.bid))
on(PriceLine, lambda x, c: s.compute(Bid.objects.get(pk=x.bid_id)))
on(Amendment, lambda a, c: s.refresh(a.contract))
on(ServiceOrder, s.on_order)
on(Acceptance, s.on_acceptance)
