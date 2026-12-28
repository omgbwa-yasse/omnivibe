"""Blocks « donation » (gift or free payment) and « pay_order » (pay a past order with its number and code)."""

from modules.website import blocks as B
from omni.sector import RuleError

from . import services as s


def donation(d, ctx):
    amounts = [a for a in d.get("amounts", []) if str(a).strip()]
    choices = "".join(
        f'<label class="omni-opt"><input type="radio" name="amount" value="{B.e(a)}"> {B.e(a)}</label>' for a in amounts
    )
    inner = (
        (f'<div class="omni-field"><span>Montant</span>{choices}</div>' if choices else "")
        + B.field(
            "amount_other" if choices else "amount",
            "Autre montant" if choices else "Montant",
            "number",
            not choices,
            extra=' min="1" step="1"',
        )
        + B.field("name", "Nom", required=True)
        + B.field("phone", "Téléphone (mobile money)", "tel", True)
        + B.field("email", "Email", "email")
        + f'<input type="hidden" name="purpose" value="{B.e(d.get("purpose", ""))}">'
    )
    return (
        B.heading(d)
        + B.md(d.get("text", ""))
        + B.flash(ctx, "donate")
        + B.post_form(ctx, "donate", inner, d.get("button_label") or "Donner")
    )


def pay_order(d, ctx):
    inner = B.field("number", "Numéro de commande", required=True) + B.field(
        "code", "Code de suivi ou téléphone", required=True
    )
    return B.heading(d) + B.flash(ctx, "pay_order") + B.post_form(ctx, "pay_order", inner, "Payer")


def on_donate(site, request, ctx):
    p = request.POST
    amount = p.get("amount_other") or p.get("amount") or ""
    wp = s.donation(
        site=site,
        amount=amount,
        name=p.get("name", ""),
        phone=p.get("phone", ""),
        email=p.get("email", ""),
        purpose=p.get("purpose", ""),
    )
    return {"redirect": wp.pay_url}


def on_pay_order(site, request, ctx):
    number, code = request.POST.get("number", "").strip(), request.POST.get("code", "").strip()
    try:
        from addons.website_shop.models import WebOrder

        o = WebOrder.objects.filter(site=site, number=number, state__in=["placed", "confirmed"]).first()
        if o and code.upper() in (o.tracking_code, o.phone.upper()):
            return {
                "redirect": s.ask(
                    site=site,
                    kind="website_shop.order",
                    object_ref=str(o.pk),
                    label=f"Commande {o.number}",
                    amount=o.total,
                    payer=o.customer,
                ).pay_url
            }
    except ImportError:
        pass
    try:
        from addons.website_restaurant.models import FoodOrder

        f = FoodOrder.objects.filter(site=site, number=number, state__in=["placed", "accepted"]).first()
        if f and code == f.phone:
            return {
                "redirect": s.ask(
                    site=site,
                    kind="website_restaurant.order",
                    object_ref=str(f.pk),
                    label=f"Commande {f.number}",
                    amount=f.total,
                    payer=f.customer,
                ).pay_url
            }
    except ImportError:
        pass
    raise RuleError("RG02", "Aucune commande à payer ne correspond.")


B.register(
    B.BlockType(
        "donation",
        "Don / paiement libre",
        {"title": "text", "text": "rich", "amounts": "strings", "purpose": "text", "button_label": "text"},
        donation,
        "Paiement",
        addon="website_payments",
        sample={"title": "Soutenez-nous", "amounts": ["2000", "5000", "10000"]},
    )
)
B.register(
    B.BlockType(
        "pay_order",
        "Payer une commande",
        {"title": "text"},
        pay_order,
        "Paiement",
        addon="website_payments",
        sample={"title": "Payer ma commande"},
    )
)
B.register_action("donate", on_donate)
B.register_action("pay_order", on_pay_order)
