"""Website add-ons linked to sector modules: a visitor's form on the public site goes through the module's own
service (its rules apply) and creates the module's record for the visitor's contact."""

import datetime as dt
from decimal import Decimal

import pytest
from django.utils import timezone

from modules.website.testing import online_site, post
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db
VISITOR = {"name": "Awa Ngono", "phone": "690112233", "email": "awa@example.cm"}


def _ok(r):
    assert r.status_code in (200, 302, 303), r.content.decode()[-500:]


def test_hotel_room_booking():
    from modules.hotel.models import Reservation, Room, RoomType

    w = world("website")
    t = RoomType.objects.create(entity=w.a, code="STD", name="Standard", capacity=2, nightly_rate=25000)
    Room.objects.create(entity=w.a, number="101", room_type=t)
    a = timezone.localdate() + dt.timedelta(days=5)
    site, c = online_site(w.a, [{"type": "room_booking", "data": {"title": "Séjour"}}])
    q = {"arrival": a.isoformat(), "departure": (a + dt.timedelta(days=2)).isoformat(), "guests": 2}
    html = c.get(f"/api/v1/s/{site.slug}/", q).content.decode()
    assert "Standard" in html and "50" in html
    _ok(post(c, site, "hotel_book", {**q, "room_type": t.pk, **VISITOR}))
    res = Reservation.objects.get(room_type=t)
    assert res.guest.name == "Awa Ngono" and res.channel == "website"
    r = post(c, site, "hotel_book", {**q, "room_type": t.pk, **VISITOR, "name": "Bob"})
    assert r.status_code == 422  # the only room is taken (RG02 of module 52)


def test_real_estate_visit_request():
    from modules.contacts.models import Contact
    from modules.real_estate_agency.models import Lead, Listing, Mandate, Visit

    w = world("website")
    owner = Contact.objects.create(entity=w.a, name="Propriétaire")
    m = Mandate.objects.create(
        entity=w.a,
        owner=owner,
        kind="rental",
        start_date=timezone.localdate(),
        end_date=timezone.localdate() + dt.timedelta(days=90),
    )
    li = Listing.objects.create(
        entity=w.a, mandate=m, title="F3 Bonapriso", city="Douala", price=250000, published=True
    )
    site, c = online_site(w.a, [{"type": "property_listings", "data": {"title": "Biens"}}])
    assert "F3 Bonapriso" in c.get(f"/api/v1/s/{site.slug}/", {"kind": "rental"}).content.decode()
    when = (timezone.localtime() + dt.timedelta(days=3)).strftime("%Y-%m-%dT10:00")
    _ok(post(c, site, "visit_request", {"listing": li.pk, "when": when, **VISITOR}))
    assert Visit.objects.get(listing=li).visitor.name == "Awa Ngono"
    assert Lead.objects.get(contact__name="Awa Ngono").kind == "rental"


def test_jobs_lists_published_openings_only():
    from modules.recruitment.models import Job, Opening
    from omni.core.models import Unit

    w = world("website")
    job = Job.objects.filter(entity=w.a).first() or Job.objects.create(entity=w.a, code="CPT", name="Comptable")
    unit = Unit.objects.create(entity=w.a, name="Finances")
    kw = {"entity": w.a, "job": job, "unit": unit}
    Opening.objects.create(**kw, title="Comptable", status="published", number="OFF-1")
    Opening.objects.create(**kw, title="Brouillon caché", status="draft", number="OFF-2")
    site, c = online_site(w.a, [{"type": "job_openings", "data": {"title": "Emplois"}}])
    html = c.get(f"/api/v1/s/{site.slug}/").content.decode()
    assert "Comptable" in html and f"/careers/{w.a.pk}/OFF-1" in html and "Brouillon caché" not in html


def test_training_registration():
    from modules.training_center.models import Registration, TrainingProgram, TrainingSession

    w = world("website")
    p = TrainingProgram.objects.create(entity=w.a, code="EXC", title="Excel avancé", duration_hours=14)
    d = timezone.localdate() + dt.timedelta(days=10)
    s = TrainingSession.objects.create(
        entity=w.a,
        program=p,
        start_date=d,
        end_date=d + dt.timedelta(days=1),
        capacity=1,
        state="open",
        price=Decimal("50000"),
    )
    site, c = online_site(w.a, [{"type": "training_sessions", "data": {"title": "Formations"}}])
    assert "Excel avancé" in c.get(f"/api/v1/s/{site.slug}/").content.decode()
    _ok(post(c, site, "training_register", {"session": s.pk, **VISITOR}))
    _ok(
        post(
            c,
            site,
            "training_register",
            {"session": s.pk, **VISITOR, "name": "Bob", "phone": "677000000", "email": "bob@example.cm"},
        )
    )
    states = sorted(Registration.objects.filter(session=s).values_list("state", flat=True))
    assert states == ["confirmed", "waiting"]


def test_membership_join_once():
    from modules.memberships.models import Member, MembershipCategory

    w = world("website")
    cat = MembershipCategory.objects.create(entity=w.a, code="STD", name="Membre", dues_amount=10000, period_months=12)
    site, c = online_site(w.a, [{"type": "membership_join", "data": {"title": "Adhérer"}}])
    _ok(post(c, site, "join", {"category": cat.pk, **VISITOR}))
    assert Member.objects.filter(entity=w.a, contact__name="Awa Ngono").count() == 1
    assert post(c, site, "join", {"category": cat.pk, **VISITOR}).status_code == 422  # RG01 already a member


def test_gym_booking_requires_rights():
    from modules.contacts.models import Contact
    from modules.gym.models import Coach, GymClass

    w = world("website")
    coach = Coach.objects.create(entity=w.a, contact=Contact.objects.create(entity=w.a, name="Paul"))
    gc = GymClass.objects.create(
        entity=w.a, name="Cardio", coach=coach, capacity=10, start=timezone.now() + dt.timedelta(days=1)
    )
    site, c = online_site(w.a, [{"type": "class_schedule", "data": {"title": "Planning"}}])
    assert "Cardio" in c.get(f"/api/v1/s/{site.slug}/").content.decode()
    assert post(c, site, "class_book", {"gym_class": gc.pk, **VISITOR}).status_code == 422  # no subscription


def test_travel_package_request():
    from modules.travel_agency.models import TravelFile, TravelPackage

    w = world("website")
    p = TravelPackage.objects.create(
        entity=w.a, name="Kribi plage", destination="Kribi", nights=3, price_per_person=120000
    )
    site, c = online_site(w.a, [{"type": "travel_packages", "data": {"title": "Voyages"}}])
    dep = (timezone.localdate() + dt.timedelta(days=20)).isoformat()
    _ok(post(c, site, "travel_request", {"package": p.pk, "departure_date": dep, **VISITOR}))
    f = TravelFile.objects.get(package=p)
    assert f.customer.name == "Awa Ngono" and (f.return_date - f.departure_date).days == 3


def test_helpdesk_ticket_from_site():
    from modules.helpdesk.models import Ticket

    w = world("website")
    site, c = online_site(w.a, [{"type": "support_request", "data": {"title": "Aide"}}])
    _ok(post(c, site, "support", {"title": "Imprimante en panne", "description": "Elle ne s'allume plus.", **VISITOR}))
    t = Ticket.objects.get(entity=w.a, title="Imprimante en panne")
    assert "Awa Ngono" in t.description
    assert post(c, site, "support", {"title": "x", "description": "y", "name": "Anonyme"}).status_code == 422


def test_donation_redirects_to_payment_page():
    from addons.website_payments.models import WebPayment

    w = world("website")
    site, c = online_site(w.a, [{"type": "donation", "data": {"title": "Don"}}])
    r = post(c, site, "donate", {"amount": "5000", **VISITOR})
    _ok(r)
    wp = WebPayment.objects.get(site=site)
    assert wp.amount == 5000 and wp.pay_url.startswith("/payer/") and wp.state == "pending"


def _screening(w):
    from modules.cinema import services as cin
    from modules.cinema.models import Hall, Show

    hall = Hall.objects.create(entity=w.a, name="Salle 1", rows=2, seats_per_row=3)
    show = Show.objects.create(entity=w.a, title="Le Grand Voyage", duration_minutes=100)
    return cin.schedule(show=show, hall=hall, start=timezone.now() + dt.timedelta(days=1), price=3000)


def test_cinema_booking_holds_then_releases_seats():
    from addons.website_cinema import services as s
    from addons.website_cinema.models import WebSeatBooking
    from modules.cinema import services as cin

    w = world("website")
    sc = _screening(w)
    site, c = online_site(w.a, [{"type": "cinema_program", "data": {"title": "Affiche"}}])
    html = c.get(f"/api/v1/s/{site.slug}/", {"screening": sc.pk}).content.decode()
    assert "Le Grand Voyage" in html and 'value="A1"' in html
    _ok(post(c, site, "cinema_book", {"screening": sc.pk, "seats": ["A1", "A2"], **VISITOR}, f"?screening={sc.pk}"))
    b = WebSeatBooking.objects.get(screening=sc)
    assert b.total == 6000 and b.state == "pending" and "A1" not in cin.free_seats(sc)
    r = post(
        c, site, "cinema_book", {"screening": sc.pk, "seats": ["A2"], **VISITOR, "email": "x@y.cm", "phone": "677"}
    )
    assert r.status_code == 422  # seat taken
    WebSeatBooking.objects.filter(pk=b.pk).update(expires_at=timezone.now() - dt.timedelta(minutes=1))
    assert s.release_overdue(w.a.pk) == 1 and "A1" in cin.free_seats(sc)


def test_cinema_payment_marks_booking_paid():
    from addons.website_cinema import services as s
    from addons.website_cinema.models import WebSeatBooking
    from modules.contacts.models import Contact

    w = world("website")
    sc = _screening(w)
    site, _ = online_site(w.a, [])
    b = s.book(site=site, screening=sc, seats=["B1"], customer=Contact.objects.create(entity=w.a, name="Zoé"))
    s.on_paid("website_payments.paid", {"kind": "website_cinema.booking", "object_ref": str(b.pk)})
    b.refresh_from_db()
    assert b.state == WebSeatBooking.State.PAID
    WebSeatBooking.objects.filter(pk=b.pk).update(expires_at=timezone.now() - dt.timedelta(minutes=1))
    assert s.release_overdue(w.a.pk) == 0  # paid bookings keep their seats


def test_portal_lists_online_orders_as_payable():
    from addons.portal.billing import PAYABLES

    assert {
        "omni_website_shop.weborder",
        "omni_website_restaurant.foodorder",
        "omni_website_cinema.webseatbooking",
    } <= set(PAYABLES)
