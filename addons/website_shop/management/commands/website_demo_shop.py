"""Demo sales site « Kola Market »: products (module Produits) with categories, listings, carousel, components,
blog with categories and tags, events calendar, cart, payment and contact. Idempotent: run it again to refresh.

    python manage.py website_demo_shop --entity 1
"""

import datetime as dt
from decimal import Decimal

from django.apps import apps
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from addons.website_shop.models import ShopListing
from modules.products.models import Product, ProductCategory, UnitOfMeasure
from modules.website import blocks as B
from modules.website import services as ws
from modules.website.models import Component, MediaAsset, MenuItem, Page, Post, PostCategory, Site, Theme
from omni.core.models import Entity

IMG = "/demo/boutique/"
CATS = [("mode", "Mode"), ("artisanat", "Artisanat"), ("epicerie", "Épicerie fine"), ("beaute", "Beauté")]
PRODUCTS = [
    # code, name, category, price, image, collection, description
    (
        "KM-ROBE",
        "Robe wax Ndolo",
        "mode",
        28000,
        "robe-wax",
        "nouveautes",
        "Robe cache-cœur en pagne wax 100 % coton, cousue à Douala. Tailles S à XL.",
    ),
    (
        "KM-SAND",
        "Sandales en cuir de Foumban",
        "mode",
        18500,
        "sandales-cuir",
        "nouveautes",
        "Cuir tanné végétal, semelle cousue main. Du 36 au 45.",
    ),
    (
        "KM-PANI",
        "Panier en raphia tressé",
        "artisanat",
        12000,
        "panier-raphia",
        "nouveautes",
        "Sac rond en raphia, tressé par une coopérative de l'Ouest.",
    ),
    (
        "KM-CAFE",
        "Café arabica de l'Ouest — 500 g",
        "epicerie",
        6500,
        "cafe-arabica",
        "best",
        "Torréfaction artisanale, notes de cacao et d'agrumes. En grains.",
    ),
    (
        "KM-KARI",
        "Beurre de karité brut — 250 ml",
        "beaute",
        4500,
        "beurre-karite",
        "best",
        "Karité non raffiné du Nord, pour la peau et les cheveux.",
    ),
    (
        "KM-LUNE",
        "Lunettes de soleil en bambou",
        "mode",
        15000,
        "lunettes-bambou",
        "best",
        "Monture en bambou, verres polarisés UV400. Étui en tissu offert.",
    ),
    (
        "KM-TASS",
        "Duo de tasses en terre cuite",
        "artisanat",
        9000,
        "tasses-terre-cuite",
        "",
        "Faites au tour à Bamessing, émaillées à l'intérieur.",
    ),
    (
        "KM-COLL",
        "Collier de perles Bamoun",
        "artisanat",
        7500,
        "collier-perles",
        "",
        "Perles de verre et de bois, fermoir laiton. Pièce unique.",
    ),
]


def _page(site, title, slug, blocks, order, parent=None):
    page = Page.objects.filter(site=site, slug=slug, parent=parent, archived_at__isnull=True).first() or Page(
        entity_id=site.entity_id, site=site, slug=slug, parent=parent, language=site.default_language
    )
    page.title, page.order = title, order
    page.blocks = [{**b, "id": b.get("id") or B.new_id()} for b in blocks if b["type"] in B.TYPES]
    ws.prepare_page(page)
    page.save()
    ws.effect_publish(page, None, {})
    page.status = Page.Status.PUBLISHED
    page.save()
    return page


class Command(BaseCommand):
    help = "Crée (ou rafraîchit) le site de démonstration de vente « Kola Market »."

    def add_arguments(self, parser):
        parser.add_argument("--entity", type=int, default=1)

    @transaction.atomic
    def handle(self, *args, entity: int, **opts):
        e = Entity.objects.get(pk=entity)
        unit = (
            UnitOfMeasure.objects.filter(entity=e, code="u").first() or UnitOfMeasure.objects.filter(entity=e).first()
        )
        theme = Theme.objects.filter(entity=e, code="elegant").first()
        site, _ = Site.objects.get_or_create(
            entity=e,
            code="kola-market",
            defaults={"name": "Kola Market", "slug": "kola-market"},
        )
        site.name, site.theme = "Kola Market", theme
        site.tagline = "Mode, artisanat et saveurs du Cameroun, livrés chez vous"
        site.footer_text = "Kola Market · Akwa, Douala · Livraison partout au Cameroun · Paiement Mobile Money"
        site.contact_email, site.contact_phone = "bonjour@kolamarket.cm", "+237 690 00 00 00"
        site.address = "Boulevard de la Liberté, Akwa, Douala"
        site.seo_title = "Kola Market — boutique en ligne"
        site.seo_description = "Robes en wax, sandales en cuir, raphia, café et karité : le meilleur du Cameroun."
        site.social = {"facebook": "https://facebook.com/kolamarket", "instagram": "https://instagram.com/kolamarket"}
        site.status = "online"
        ws.check_site(site)
        site.save()

        # Products of module Produits, published on the site
        cats = {}
        for code, name in CATS:
            cats[code], _ = ProductCategory.objects.get_or_create(
                entity=e, code=code, defaults={"labels": {"fr": name, "en": name}}
            )
        for i, (code, name, cat, price, img, coll, desc) in enumerate(PRODUCTS):
            p, _ = Product.objects.update_or_create(
                entity=e,
                code=code,
                defaults={
                    "name": name,
                    "description": desc,
                    "category": cats[cat],
                    "unit": unit,
                    "sale_price": Decimal(price),
                    "currency": "XAF",
                },
            )
            ShopListing.objects.update_or_create(
                entity=e,
                site=site,
                product=p,
                defaults={"image_url": f"{IMG}{img}.webp", "collection": coll, "order": i, "is_published": True},
            )
            MediaAsset.objects.get_or_create(
                entity=e,
                site=site,
                url=f"{IMG}{img}.webp",
                defaults={"name": name, "alt": name, "tags": [dict(CATS)[cat]]},
            )

        # Reusable components
        comps = {
            "bandeau-promo": (
                "Bandeau promo",
                [
                    {
                        "type": "cta",
                        "data": {
                            "title": "−15 % sur la collection wax avec le code KOLA15",
                            "button_label": "J'en profite",
                            "button_link": "/s/kola-market/boutique?category=mode",
                        },
                        "style": {"padding": "sm"},
                    },
                ],
            ),
            "reassurance": (
                "Nos engagements",
                [
                    {
                        "type": "features",
                        "data": {
                            "title": "",
                            "items": [
                                {
                                    "icon": "truck",
                                    "title": "Livraison 24-72 h",
                                    "text": "Douala et Yaoundé en 24 h, partout ailleurs en 72 h.",
                                },
                                {
                                    "icon": "smartphone",
                                    "title": "Mobile Money",
                                    "text": "Orange Money, MTN MoMo ou paiement à la livraison.",
                                },
                                {
                                    "icon": "undo-2",
                                    "title": "Retour 14 jours",
                                    "text": "Échange ou remboursement sans discussion.",
                                },
                                {
                                    "icon": "handshake",
                                    "title": "Commerce équitable",
                                    "text": "Artisans payés au juste prix.",
                                },
                            ],
                        },
                    },
                ],
            ),
        }
        for code, (name, blocks) in comps.items():
            c = Component.objects.filter(site=site, code=code).first() or Component(entity=e, site=site, code=code)
            c.name, c.blocks = name, [{**b, "id": B.new_id()} for b in blocks]
            ws.check_component(c)
            c.save()

        base = f"/s/{site.slug}"
        car = {
            "type": "carousel",
            "data": {
                "height": 460,
                "slides": [
                    {
                        "image": f"{IMG}banner1.webp",
                        "title": "La nouvelle collection wax",
                        "text": "Des imprimés qui racontent une histoire.",
                        "button_label": "Découvrir",
                        "button_link": f"{base}/boutique?category=mode",
                    },
                    {
                        "image": f"{IMG}banner2.webp",
                        "title": "Fait main au Cameroun",
                        "text": "Raphia, cuir, perles : l'artisanat de nos régions.",
                        "button_label": "Voir l'artisanat",
                        "button_link": f"{base}/boutique?category=artisanat",
                    },
                    {
                        "image": f"{IMG}banner3.webp",
                        "title": "Livré chez vous en 24 h",
                        "text": "Payez par Mobile Money, à la commande ou à la livraison.",
                        "button_label": "Commander",
                        "button_link": f"{base}/boutique",
                    },
                ],
            },
        }
        home = _page(
            site,
            "Accueil",
            "",
            [
                {"type": "component", "data": {"code": "bandeau-promo"}},
                car,
                {"type": "product_categories", "data": {"title": "Nos rayons", "shop_link": f"{base}/boutique"}},
                {
                    "type": "products",
                    "data": {
                        "title": "Nouveautés",
                        "collection": "nouveautes",
                        "layout": "carousel",
                        "follow_filters": False,
                        "cart_link": f"{base}/panier",
                    },
                },
                {"type": "component", "data": {"code": "reassurance"}},
                {
                    "type": "products",
                    "data": {"title": "Meilleures ventes", "collection": "best", "columns": 3, "follow_filters": False},
                },
                {
                    "type": "testimonials",
                    "data": {
                        "title": "Ils nous font confiance",
                        "items": [
                            {
                                "quote": "Robe magnifique, livrée le lendemain à Bonamoussadi !",
                                "author": "Christelle M.",
                                "role": "Douala",
                            },
                            {
                                "quote": "Le café de l'Ouest est devenu mon rituel du matin.",
                                "author": "Hervé T.",
                                "role": "Yaoundé",
                            },
                            {
                                "quote": "Paiement MoMo simple et rapide, je recommande.",
                                "author": "Aïcha B.",
                                "role": "Garoua",
                            },
                        ],
                    },
                },
                {"type": "posts", "data": {"title": "Le journal de Kola", "count": 3}},
                {
                    "type": "newsletter",
                    "data": {
                        "title": "−10 % sur votre première commande",
                        "text": "Inscrivez-vous à notre lettre d'information.",
                    },
                },
            ],
            0,
        )
        shop = _page(
            site,
            "Boutique",
            "boutique",
            [
                {"type": "breadcrumb", "data": {}},
                {"type": "product_categories", "data": {"title": "Boutique"}},
                {"type": "products", "data": {"title": "", "count": 48, "columns": 4, "cart_link": f"{base}/panier"}},
                {"type": "component", "data": {"code": "reassurance"}},
            ],
            1,
        )
        cart = _page(
            site,
            "Panier",
            "panier",
            [
                {"type": "breadcrumb", "data": {}},
                {"type": "cart", "data": {"title": "Votre panier"}},
                {"type": "order_tracking", "data": {"title": "Suivre ma commande"}},
                {"type": "pay_order", "data": {"title": "Payer une commande par Mobile Money"}},
            ],
            2,
        )
        journal = _page(
            site,
            "Journal",
            "journal",
            [
                {"type": "breadcrumb", "data": {}},
                {"type": "post_categories", "data": {"title": "Rubriques"}},
                {"type": "posts", "data": {"title": "Tous les articles", "count": 12, "follow_filters": True}},
                {"type": "tag_cloud", "data": {"title": "Étiquettes"}},
                {"type": "rss", "data": {"title": "Restez informé"}},
            ],
            3,
        )
        agenda = _page(
            site,
            "Agenda",
            "agenda",
            [
                {"type": "breadcrumb", "data": {}},
                {
                    "type": "events_calendar",
                    "data": {
                        "title": "Ventes privées et ateliers",
                        "link": f"{base}/agenda#inscription",
                        "venue": "Akwa, Kola",
                    },
                },
                {
                    "type": "events",
                    "data": {"title": "Inscription", "count": 6, "venue": "Akwa, Kola"},
                    "style": {"anchor": "inscription"},
                },
            ],
            4,
        )
        gallery = _page(
            site,
            "Nos créations",
            "creations",
            [
                {"type": "breadcrumb", "data": {}},
                {"type": "portfolio", "data": {"title": "Nos créations", "columns": 4}},
            ],
            5,
        )
        contact = _page(
            site,
            "Contact",
            "contact",
            [
                {"type": "breadcrumb", "data": {}},
                {
                    "type": "columns",
                    "data": {
                        "columns": [
                            {
                                "title": "Boutique d'Akwa",
                                "body": "Boulevard de la Liberté, Douala\n\nLun–Sam : 9 h – 19 h",
                            },
                            {
                                "title": "Service client",
                                "body": "+237 690 00 00 00 (WhatsApp)\n\nbonjour@kolamarket.cm",
                            },
                        ]
                    },
                },
                {"type": "form", "data": {"form": "contact"}},
                {"type": "map", "data": {"address": "Akwa, Douala, Cameroun"}},
                {"type": "search", "data": {"title": "Vous cherchez autre chose ?"}},
            ],
            6,
        )
        Site.objects.filter(pk=site.pk).update(home_page=home)
        if apps.is_installed("modules.forms"):
            from modules.forms.models import Form

            Form.objects.filter(entity=e, code="contact", status="draft").update(status="published")

        # Menus
        MenuItem.objects.filter(site=site).delete()
        for i, (label, page) in enumerate(
            [
                ("Accueil", home),
                ("Boutique", shop),
                ("Agenda", agenda),
                ("Journal", journal),
                ("Nos créations", gallery),
                ("Contact", contact),
                ("Panier", cart),
            ]
        ):
            MenuItem.objects.create(entity=e, site=site, location="header", page=page, label=label, order=i)
        for i, (label, url) in enumerate(
            [
                ("Livraison et retours", f"{base}/boutique"),
                ("Suivre ma commande", f"{base}/panier"),
                ("Flux RSS", f"{base}/blog/rss.xml"),
            ]
        ):
            MenuItem.objects.create(entity=e, site=site, location="footer", url=url, label=label, order=i)

        # Blog: categories and tags
        news = PostCategory.objects.filter(entity=e, code="actualites").first()
        tips = PostCategory.objects.filter(entity=e, code="conseils").first()
        posts = [
            (
                "Comment entretenir votre robe en wax",
                "entretien-wax",
                tips,
                ["wax", "mode", "entretien"],
                "robe-wax",
                "Lavage à froid, séchage à l'ombre : nos conseils pour garder des couleurs éclatantes.",
            ),
            (
                "Du caféier à la tasse : notre café de l'Ouest",
                "cafe-de-l-ouest",
                news,
                ["café", "terroir"],
                "cafe-arabica",
                "Visite chez nos producteurs de Dschang, où l'arabica pousse à 1 400 m.",
            ),
            (
                "Le karité, trésor du Nord",
                "karite-tresor-du-nord",
                tips,
                ["beauté", "karité", "terroir"],
                "beurre-karite",
                "Hydratation, cheveux, massages : cinq usages du beurre de karité brut.",
            ),
            (
                "Rencontre avec les tresseuses de raphia",
                "tresseuses-raphia",
                news,
                ["artisanat", "raphia"],
                "panier-raphia",
                "Elles sont douze, à Bafoussam, et chaque panier leur demande deux jours.",
            ),
        ]
        for i, (title, slug, cat, tags, img, excerpt) in enumerate(posts):
            p = Post.objects.filter(site=site, slug=slug).first() or Post(entity=e, site=site, slug=slug)
            p.title, p.category, p.tags, p.cover_url, p.excerpt = title, cat, tags, f"{IMG}{img}.webp", excerpt
            p.author_name, p.status = "L'équipe Kola", "published"
            p.published_at = timezone.now() - dt.timedelta(days=3 * i + 1)
            p.blocks = [{"type": "text", "data": {"body": excerpt + "\n\nRetrouvez nos produits dans la boutique."}}]
            ws.check_post(p)
            p.save()

        # Events (module Événementiel) for the calendar
        if apps.is_installed("modules.events"):
            from modules.events.models import Event, TicketType

            now = timezone.localtime().replace(minute=0, second=0, microsecond=0)
            for days, name, venue, price in [
                (5, "Vente privée — collection wax", "Boutique d'Akwa", 0),
                (12, "Atelier tressage de raphia", "Boutique d'Akwa", 5000),
                (19, "Dégustation de café de l'Ouest", "Kola Café, Bonapriso", 2000),
            ]:
                start = (now + dt.timedelta(days=days)).replace(hour=15)
                ev, _ = Event.objects.get_or_create(
                    entity=e,
                    name=name,
                    defaults={
                        "venue": venue,
                        "start": start,
                        "end": start + dt.timedelta(hours=3),
                        "capacity": 30,
                        "state": "published",
                    },
                )
                TicketType.objects.get_or_create(
                    entity=e, event=ev, name="Entrée", defaults={"price": Decimal(price), "quota": 30}
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"Site « {site.name} » en ligne : /s/{site.slug}/ ({Page.objects.filter(site=site).count()} pages)"
            )
        )
