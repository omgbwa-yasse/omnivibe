"""Blocks « products », « cart » and « order_tracking », with their POST handlers."""

from modules.website import blocks as B

from . import services as s

COOKIE = "omni_cart_{}"


def _token(ctx):
    return ctx["request"].COOKIES.get(COOKIE.format(ctx["site"].pk))


# badge shown on a product card, from the listing's collection (Boutique en ligne → Produits du site)
BADGES = {"nouveautes": "Nouveauté", "nouveaute": "Nouveauté", "promo": "Promo", "ebook": "E-book",
          "meilleures-ventes": "Meilleure vente", "best": "Meilleure vente", "selection": "Sélection"}


def products(d, ctx):
    qs = s.listings(ctx["site"], d.get("collection", ""))
    g = ctx["request"].GET
    follow = d.get("follow_filters", True)
    if follow and g.get("category"):
        qs = qs.filter(product__category__code=g["category"][:40])
    if follow and g.get("q"):
        qs = qs.filter(product__name__icontains=g["q"][:60])
    items = list(qs[: int(d.get("count") or 12)])
    if not items:
        return (
            B.heading(d)
            + '<p class="muted">Boutique : publiez des produits (Boutique en ligne → Produits du site).</p>'
        )
    cards = []
    quick = d.get("quick_add", True)
    for li in items:
        p = li.product
        qty = (
            '<input type="hidden" name="quantity" value="1">'
            if quick
            else '<input type="number" name="quantity" value="1" min="1" max="99" aria-label="Quantité" '
            'style="width:70px">'
        )
        add = (
            B.post_form(
                ctx, "cart_add", f'<input type="hidden" name="listing" value="{li.pk}">{qty}', "Ajouter au panier"
            )
            if li.in_stock
            else '<p class="muted">Épuisé</p>'
        )
        badge = BADGES.get(li.collection, "") if d.get("badges", True) else ""
        badge = "Épuisé" if not li.in_stock and d.get("badges", True) else badge
        name = li.title or p.name
        text = "" if quick else B.md(li.description or p.description)
        cards.append(
            f'<div class="card product">{f"<span class=badge>{B.e(badge)}</span>" if badge else ""}'
            f'{B.img(li.image_url, name, "shot")}<h3>{B.e(name)}</h3>{text}'
            f'<p class="amount">{B.money_text(p.sale_price, p.currency)}</p>{add}</div>'
        )
    head = B.heading(d)
    if d.get("more_link"):
        more = f'<a class="link" href="{B.e(d["more_link"])}">{B.e(d.get("more_label") or "Voir tout")} →</a>'
        head = f'<div class="rail-head">{head}{more}</div>'
    return (
        head
        + B.flash(ctx, "cart_add")
        + (
            f'<div class="product-row">{"".join(cards)}</div>'
            if d.get("layout") == "carousel"
            else f'<div class="grid g{min(int(d.get("columns") or 3), 4)}">' + "".join(cards) + "</div>"
        )
        + (f'<p><a class="btn" href="{B.e(d["cart_link"])}">Voir le panier</a></p>' if d.get("cart_link") else "")
    )


def cart(d, ctx):
    c = s.cart_of(ctx["site"], _token(ctx))
    rows = s.lines(c)
    done = (ctx.get("action_state") or {}).get("checkout") or {}
    if done.get("message"):
        return B.heading(d) + B.flash(ctx, "checkout")
    if not rows:
        return B.heading(d) + B.flash(ctx, "cart_update") + '<p class="muted">Votre panier est vide.</p>'
    trs = "".join(
        f"<tr><td>{B.e(r['label'])}</td><td>{B.money_text(r['unit_price'], r['currency'])}</td><td>"
        + B.post_form(
            ctx,
            "cart_update",
            f'<input type="hidden" name="listing" value="{r["listing"].pk}">'
            f'<input type="number" name="quantity" value="{r["quantity"]}" min="0" max="99" '
            f'aria-label="Quantité" style="width:70px">',
            "Mettre à jour",
        )
        + f"</td><td>{B.money_text(r['amount'], r['currency'])}</td></tr>"
        for r in rows
    )
    total = sum(r["amount"] for r in rows)
    form = B.post_form(
        ctx,
        "checkout",
        B.field("name", "Nom complet", required=True)
        + B.field("email", "Email", "email")
        + B.field("phone", "Téléphone", "tel", True)
        + B.select(
            "delivery",
            "Retrait ou livraison",
            [("pickup", "Retrait en boutique"), ("delivery", "Livraison à domicile")],
        )
        + B.field("address", "Adresse de livraison")
        + B.field("notes", "Remarque", "textarea"),
        d.get("button_label") or "Commander",
    )
    return (
        B.heading(d)
        + B.flash(ctx, "cart_update")
        + B.flash(ctx, "checkout")
        + f'<table class="omni"><thead><tr><th>Article</th><th>Prix</th><th>Quantité</th><th>Montant</th></tr></thead>'
        f'<tbody>{trs}</tbody></table><p class="amount">Total : {B.money_text(total, rows[0]["currency"])}</p>{form}'
    )


def tracking(d, ctx):
    st = (ctx.get("action_state") or {}).get("track_order") or {}
    form = B.post_form(
        ctx,
        "track_order",
        B.field("number", "Numéro de commande", required=True) + B.field("code", "Code de suivi", required=True),
        "Suivre",
    )
    return B.heading(d) + B.flash(ctx, "track_order") + ("" if st.get("message") else form)


def _cart(site, request, create=True):
    tok = request.COOKIES.get(COOKIE.format(site.pk))
    return s.cart_of(site, tok, create=create)


def on_add(site, request, ctx):
    c = _cart(site, request)
    s.add(c, int(request.POST.get("listing") or 0), int(request.POST.get("quantity") or 1))
    return {"message": "Ajouté au panier.", "cookies": {COOKIE.format(site.pk): c.token}}


def on_update(site, request, ctx):
    c = _cart(site, request)
    s.set_quantity(c, int(request.POST.get("listing") or 0), int(request.POST.get("quantity") or 0))
    return {"message": "Panier mis à jour.", "cookies": {COOKIE.format(site.pk): c.token}}


def on_checkout(site, request, ctx):
    c = _cart(site, request, create=False)
    if c is None:
        return {"error": "Votre panier est vide."}
    p = request.POST
    o = s.place_order(
        cart=c,
        name=p.get("name", ""),
        email=p.get("email", ""),
        phone=p.get("phone", ""),
        delivery=p.get("delivery", "pickup"),
        address=p.get("address", ""),
        notes=p.get("notes", ""),
    )
    return {
        "message": f"Merci ! Votre commande **{o.number}** est enregistrée "
        f"({B.money_text(o.total, o.currency)}). Code de suivi : **{o.tracking_code}**."
        + B.after_order("website_shop.order", o, o.total, ctx)
    }


LABELS = {
    "placed": "reçue",
    "confirmed": "confirmée",
    "shipped": "expédiée",
    "delivered": "livrée",
    "cancelled": "annulée",
}


def on_track(site, request, ctx):
    o = s.track(site, request.POST.get("number", ""), request.POST.get("code", ""))
    if o is None:
        return {"error": "Aucune commande ne correspond."}
    return {"message": f"Commande **{o.number}** : {LABELS.get(o.state, o.state)}."}


B.register(
    B.BlockType(
        "products",
        "Produits (boutique)",
        {
            "title": "text",
            "collection": "text",
            "count": "int",
            "columns": "int",
            "layout": ("grid", "carousel"),
            "follow_filters": "bool",
            "cart_link": "url",
            "more_label": "text",
            "more_link": "url",
            "badges": "bool",
            "quick_add": "bool",
        },
        products,
        "Boutique",
        addon="website_shop",
        sample={"title": "Nos produits", "count": 12, "cart_link": "/panier"},
    )
)
B.register(
    B.BlockType(
        "cart",
        "Panier et commande",
        {"title": "text", "button_label": "text"},
        cart,
        "Boutique",
        addon="website_shop",
        sample={"title": "Votre panier"},
    )
)
B.register(
    B.BlockType(
        "order_tracking",
        "Suivi de commande",
        {"title": "text"},
        tracking,
        "Boutique",
        addon="website_shop",
        sample={"title": "Suivre ma commande"},
    )
)
B.register_action("cart_add", on_add)
B.register_action("cart_update", on_update)
B.register_action("checkout", on_checkout)
B.register_action("track_order", on_track)


def categories(d, ctx):
    """Product categories (module Produits) that have products published on the site, with their count."""
    from collections import Counter

    from modules.products.models import ProductCategory

    counts = Counter(
        s.listings(ctx["site"]).exclude(product__category__isnull=True).values_list("product__category_id", flat=True)
    )
    rows = ProductCategory.objects.filter(pk__in=counts).order_by("order", "code")
    target = d.get("shop_link") or f"{ctx['base']}{ctx['path']}"
    current = ctx["request"].GET.get("category", "")

    def cls(active: bool) -> str:
        return "chip on" if active else "chip"

    links = [f'<a class="{cls(not current)}" href="{B.e(target)}">Tout</a>'] + [
        f'<a class="{cls(c.code == current)}" href="{B.e(target)}?category={B.e(c.code)}">'
        f"{B.e(c.label(ctx.get('lang')))} <small>({counts[c.pk]})</small></a>"
        for c in rows
    ]
    search = (
        f'<form class="shop-search" method="get" action="{B.e(target)}"><input type="search" name="q" '
        f'placeholder="Rechercher un produit" value="{B.e(ctx["request"].GET.get("q", ""))}" '
        'aria-label="Rechercher"><button class="btn" type="submit">Rechercher</button></form>'
        if d.get("search", True)
        else ""
    )
    return B.heading(d) + f'<div class="chips">{"".join(links)}</div>' + search


B.register(
    B.BlockType(
        "product_categories",
        "Catégories de produits",
        {"title": "text", "shop_link": "url", "search": "bool"},
        categories,
        "Boutique",
        addon="website_shop",
        sample={"title": "Nos rayons", "shop_link": "/boutique"},
    )
)
