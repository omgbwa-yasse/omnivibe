"""Global search provider of module 116. A confidential subject is searched only for users allowed to read it."""
from __future__ import annotations

from django.db.models import Q
from django.utils.translation import gettext as _

from omni.search import Hit

from .selectors import can_see_confidential, visible_mails


def provider(*, user, query: str, limit: int) -> list[Hit]:
    by_number = Q(number__icontains=query) | Q(their_reference__icontains=query)
    by_subject = Q(subject__icontains=query)
    candidates = (visible_mails(user).filter(by_number | by_subject).select_related("correspondent")
                  .order_by("-date", "-number")[: limit * 4])
    hits: list[Hit] = []
    for m in candidates:
        visible = can_see_confidential(user, m)
        q = query.lower()
        if not visible and q not in m.number.lower() and q not in (m.their_reference or "").lower():
            continue                                    # matched only on a masked subject
        title = m.subject if visible else str(_("Confidential mail"))
        hits.append(Hit("correspondence", "mail", str(m.pk), f"{m.number} — {title}",
                        f"{m.correspondent.name} · {m.get_status_display()}", f"/mail/{m.pk}"))
        if len(hits) == limit:
            break
    return hits
