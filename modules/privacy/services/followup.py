"""F11 — reminders and alerts (at most once a day per object); F12 — erasure of requesters."""
from __future__ import annotations

import datetime as dt

from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from .. import events
from .. import settings as conf
from ..models import Breach, Processing, SubjectRequest
from .requests import _dpos, purge


def _send(model, obj, event: str, recipients: list[int], title: str, link: str, today: dt.date) -> None:
    with transaction.atomic():
        model.objects.filter(pk=obj.pk).update(last_reminder=today)
        events.emit(event, **events.payload(obj, None, link, recipient_ids=sorted(set(recipients)), title=title))


def daily(now: dt.datetime | None = None) -> dict[str, int]:
    now = now or timezone.now()
    today = timezone.localdate(now)
    out = {"due_soon": 0, "overdue": 0, "breaches": 0, "reviews": 0, "purged": 0}
    for r in SubjectRequest.objects.filter(status__in=SubjectRequest.OPEN).exclude(last_reminder=today):
        left = (r.due_on - today).days
        who = [r.handler_id] if r.handler_id else _dpos(r.entity_id)
        link = f"/privacy/requests/{r.id}"
        if left < 0:
            _send(SubjectRequest, r, events.REQUEST_OVERDUE, who + _dpos(r.entity_id),
                  _("Data subject request %(n)s is overdue") % {"n": r.number}, link, today)
            out["overdue"] += 1
        elif left in conf.reminder_days(r.entity_id):
            _send(SubjectRequest, r, events.REQUEST_DUE_SOON, who,
                  _("Data subject request %(n)s due in %(k)s day(s)") % {"n": r.number, "k": left}, link, today)
            out["due_soon"] += 1
    for b in Breach.objects.exclude(status=Breach.Status.CLOSED).exclude(last_reminder=today):
        if b.authority_notified_at or b.risk == Breach.Risk.NONE:
            continue
        if b.notify_deadline - now > dt.timedelta(hours=24):
            continue
        late = b.notify_deadline < now
        title = (_("Breach %(n)s: the notification deadline has passed") if late else
                 _("Breach %(n)s: notification deadline on %(d)s")) % {
            "n": b.number, "d": timezone.localtime(b.notify_deadline).strftime("%d/%m/%Y %H:%M")}
        _send(Breach, b, events.BREACH_DEADLINE, _dpos(b.entity_id), title, f"/privacy/breaches/{b.id}", today)
        out["breaches"] += 1
    for p in Processing.objects.filter(status=Processing.Status.ACTIVE, next_review_on__lte=today) \
            .exclude(last_reminder__gte=today - dt.timedelta(days=30)):
        _send(Processing, p, events.REVIEW_DUE, [p.owner_id] if p.owner_id else _dpos(p.entity_id),
              _("Processing %(n)s is due for review") % {"n": p.number}, f"/privacy/processings/{p.id}", today)
        out["reviews"] += 1
    out["purged"] = purge(today)
    return out
