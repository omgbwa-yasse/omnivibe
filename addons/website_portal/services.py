"""RG01 — the portal lists by itself every record linked to the visitor's contact (orders, bookings, tickets,
appointments…). RG02 — this add-on makes the online orders of the shop and of the restaurant payable from the
portal while they are not delivered (mobile money, rules of the portal's billing)."""

from django.apps import apps


def _paid(kind: str, obj) -> bool:
    if not apps.is_installed("addons.website_payments"):
        return False
    from addons.website_payments.models import WebPayment

    return WebPayment.objects.filter(kind=kind, object_ref=str(obj.pk), state="paid").exists()


def _settle(obj, payment, robot) -> None:
    """Nothing to post: the payment is recorded in module Payments; the order keeps its own life cycle."""


def register() -> None:
    from addons.portal.billing import PAYABLES, Payable

    if apps.is_installed("addons.website_shop"):
        PAYABLES["omni_website_shop.weborder"] = Payable(
            source="website_portal_shop",
            due=lambda o: (
                None
                if o.state in ("delivered", "cancelled") or o.invoice_id or _paid("website_shop.order", o)
                else o.total
            ),
            label=lambda o: f"Commande en ligne {o.number}",
            settle=_settle,
        )
    if apps.is_installed("addons.website_restaurant"):
        PAYABLES["omni_website_restaurant.foodorder"] = Payable(
            source="website_portal_food",
            due=lambda o: None if o.state in ("done", "refused") or _paid("website_restaurant.order", o) else o.total,
            label=lambda o: f"Commande restaurant {o.number}",
            settle=_settle,
        )
    if apps.is_installed("addons.website_cinema"):
        PAYABLES["omni_website_cinema.webseatbooking"] = Payable(
            source="website_portal_cinema",
            due=lambda o: o.total if o.state == "pending" else None,
            label=lambda o: f"Places de cinéma {o.number}",
            settle=_cinema_paid,
        )


def _cinema_paid(obj, payment, robot) -> None:
    from addons.website_cinema.services import mark_paid

    mark_paid(obj)
