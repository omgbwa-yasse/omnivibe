"""Round optimizer.

RG01 — distances are straight lines (haversine) between the depot (the plan's, else the default one) and the
       points of the deliveries; a delivery without coordinates keeps its place at the end, and is listed.
RG02 — order: nearest neighbour from the depot, improved by 2-opt; with `return_to_depot` the way back counts.
RG03 — the new order is written by the fleet module's own service (rounds.reorder), so only a planned round is
       changed, with the actor's rights; the distances before and after are kept.
"""
from __future__ import annotations

import math
from decimal import Decimal

from omni.sector import RuleError

from .models import Depot, Plan, Point


def km(a, b) -> float:
    lat1, lon1, lat2, lon2 = map(math.radians, (float(a[0]), float(a[1]), float(b[0]), float(b[1])))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 6371.0 * 2 * math.asin(math.sqrt(h))


def length(start, pts, back: bool) -> float:
    if not pts:
        return 0.0
    total = km(start, pts[0]) + sum(km(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
    return total + (km(pts[-1], start) if back else 0.0)


def best_order(start, pts: list, back: bool) -> list[int]:
    left, order, cur = set(range(len(pts))), [], start
    while left:
        nxt = min(left, key=lambda i: km(cur, pts[i]))
        order.append(nxt)
        left.discard(nxt)
        cur = pts[nxt]
    improved = True
    while improved:
        improved = False
        for i in range(len(order) - 1):
            for j in range(i + 1, len(order)):
                cand = order[:i] + order[i:j + 1][::-1] + order[j + 1:]
                if length(start, [pts[k] for k in cand], back) + 1e-9 < length(start, [pts[k] for k in order], back):
                    order, improved = cand, True
    return order


def optimize(p: Plan, *, actor=None, **_):
    from modules.fleet.services.rounds import reorder
    depot = p.depot or Depot.objects.filter(entity_id=p.entity_id, is_default=True).first()
    if depot is None:
        raise RuleError("RG01", "Choose a depot, or mark one as default.", "depot")
    start = (depot.latitude, depot.longitude)
    deliveries = list(p.round.deliveries.order_by("sequence", "id"))
    coords = {pt.delivery_id: (pt.latitude, pt.longitude)
              for pt in Point.objects.filter(delivery__in=deliveries)}
    placed = [d for d in deliveries if d.pk in coords]
    unplaced = [d for d in deliveries if d.pk not in coords]
    pts = [coords[d.pk] for d in placed]
    before = length(start, pts, p.return_to_depot)
    order = best_order(start, pts, p.return_to_depot)
    after = length(start, [pts[i] for i in order], p.return_to_depot)
    reorder(actor=actor, round_=p.round, delivery_ids=[str(placed[i].pk) for i in order] +
            [str(d.pk) for d in unplaced])
    p.km_before, p.km_after = Decimal(str(round(before, 1))), Decimal(str(round(after, 1)))
    p.unplaced, p.applied, p.depot = [d.number for d in unplaced], True, depot
    p.save()
    return p
