"""Blocks « food_menu » (with optional online ordering) and « table_booking »."""

from modules.website import blocks as B

from . import services as s

COURSES = {"starter": "Entrées", "main": "Plats", "dessert": "Desserts", "drink": "Boissons"}


def food_menu(d, ctx):
    items = list(s.menu(ctx["site"].entity_id))
    if not items:
        return B.heading(d) + '<p class="muted">Carte : ajoutez des plats disponibles dans le module Restaurant.</p>'
    order = bool(d.get("ordering"))
    st = (ctx.get("action_state") or {}).get("food_order") or {}
    if order and st.get("message"):
        return B.heading(d) + B.flash(ctx, "food_order")
    parts = []
    for course, label in COURSES.items():
        rows = [m for m in items if m.course == course]
        if not rows:
            continue
        parts.append(f'<h3>{label}</h3><table class="omni">')
        for m in rows:
            q = (
                (
                    f'<td><input type="number" name="q_{m.pk}" min="0" max="50" value="0" style="width:64px" '
                    f'aria-label="Quantité {B.e(m.product.name)}"></td>'
                )
                if order
                else ""
            )
            parts.append(
                f"<tr><td><strong>{B.e(m.product.name)}</strong><br><small>{B.e(m.product.description)}</small>"
                f'</td><td class="num">{B.money_text(m.product.sale_price, m.product.currency)}</td>{q}</tr>'
            )
        parts.append("</table>")
    body = "".join(parts)
    if not order:
        return B.heading(d) + body
    form_fields = (
        B.field("name", "Nom", required=True)
        + B.field("phone", "Téléphone", "tel", True)
        + B.select("mode", "Retrait ou livraison", [("pickup", "À emporter"), ("delivery", "Livraison")])
        + B.field("address", "Adresse de livraison")
        + B.field("wanted_at", "Pour quand ?", "datetime-local")
        + B.field("notes", "Remarque", "textarea")
    )
    return (
        B.heading(d)
        + B.flash(ctx, "food_order")
        + B.post_form(ctx, "food_order", body + form_fields, d.get("button_label") or "Commander")
    )


def booking(d, ctx):
    st = (ctx.get("action_state") or {}).get("table_booking") or {}
    if st.get("message"):
        return B.heading(d) + B.flash(ctx, "table_booking")
    form = B.post_form(
        ctx,
        "table_booking",
        B.field("name", "Nom", required=True)
        + B.field("phone", "Téléphone", "tel", True)
        + B.field("start", "Date et heure", "datetime-local", True)
        + B.field("covers", "Nombre de personnes", "number", True, "2", ' min="1" max="200"')
        + B.field("notes", "Remarque (allergies, occasion…)", "textarea"),
        d.get("button_label") or "Réserver",
    )
    return B.heading(d) + B.md(d.get("intro", "")) + B.flash(ctx, "table_booking") + form


def on_order(site, request, ctx):
    p = request.POST
    q = {k[2:]: v for k, v in p.items() if k.startswith("q_")}
    o = s.place_order(
        site=site,
        quantities=q,
        name=p.get("name", ""),
        phone=p.get("phone", ""),
        mode=p.get("mode", "pickup"),
        address=p.get("address", ""),
        wanted_at=p.get("wanted_at", ""),
        notes=p.get("notes", ""),
    )
    return {
        "message": f"Merci ! Commande **{o.number}** reçue ({B.money_text(o.total)}). Nous vous appelons pour "
        f"confirmer." + B.after_order("website_restaurant.order", o, o.total, ctx)
    }


def on_booking(site, request, ctx):
    p = request.POST
    b = s.request_booking(
        site=site,
        name=p.get("name", ""),
        phone=p.get("phone", ""),
        start=p.get("start", ""),
        covers=int(p.get("covers") or 0),
        notes=p.get("notes", ""),
    )
    return {
        "message": f"Merci ! Votre demande de table pour {b.covers} le {b.start:%d/%m/%Y à %H:%M} est enregistrée. "
        f"Nous vous confirmons très vite."
    }


B.register(
    B.BlockType(
        "food_menu",
        "Carte du restaurant",
        {"title": "text", "ordering": "bool", "button_label": "text"},
        food_menu,
        "Restaurant",
        addon="website_restaurant",
        sample={"title": "Notre carte", "ordering": True},
    )
)
B.register(
    B.BlockType(
        "table_booking",
        "Réservation de table",
        {"title": "text", "intro": "rich", "button_label": "text"},
        booking,
        "Restaurant",
        addon="website_restaurant",
        sample={"title": "Réserver une table"},
    )
)
B.register_action("food_order", on_order)
B.register_action("table_booking", on_booking)
