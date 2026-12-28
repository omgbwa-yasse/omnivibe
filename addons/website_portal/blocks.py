"""Block « customer_area »: the way in to the customer portal of the entity (sign-in by a code sent by email or
SMS); the portal shows the visitor's orders, bookings, appointments, tickets, invoices and lets them pay."""

from modules.website import blocks as B


def render(d, ctx):
    url = f"/customer-portal/{ctx['site'].entity_id}"
    items = d.get("items") or [
        "Suivre mes commandes et réservations",
        "Retrouver mes factures et les payer en ligne",
        "Télécharger mes documents",
    ]
    lis = "".join(f"<li>{B.e(i)}</li>" for i in items)
    return (
        B.heading(d)
        + B.md(d.get("text", ""))
        + f"<ul>{lis}</ul>"
        + B.button(d.get("button_label") or "Accéder à mon espace", url)
    )


B.register(
    B.BlockType(
        "customer_area",
        "Espace client",
        {"title": "text", "text": "rich", "items": "strings", "button_label": "text"},
        render,
        "Contact",
        addon="website_portal",
        sample={
            "title": "Mon espace client",
            "text": "Connectez-vous avec le code reçu par email ou SMS, sans mot de passe.",
        },
    )
)
