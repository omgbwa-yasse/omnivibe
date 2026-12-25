"""Module 136 Historical archives: one test per rule (RG01–RG27) and per acceptance criterion of docs/02."""
import datetime as dt
import hashlib
from decimal import Decimal as D

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from modules.historical_archives import interop
from modules.historical_archives import services as s
from modules.historical_archives.models import (
    Accession,
    AccessRule,
    Building,
    Carrier,
    Cart,
    ConditionReport,
    Container,
    ContainerType,
    Creator,
    DescriptionLevel,
    DescriptionUnit,
    DigitalObject,
    EnvironmentReading,
    ExhibitionLoan,
    LoanItem,
    MediumType,
    PreservationAction,
    Reader,
    ReaderCategory,
    ReadingRequest,
    ReproductionOrder,
    ReproductionType,
    Room,
    Shelf,
    TransferLine,
    TransferSlip,
    Treatment,
    TreatmentType,
    Weeding,
)
from modules.historical_archives.workflows import (
    accession_flow,
    loan_flow,
    preservation_flow,
    request_flow,
    slip_flow,
    treatment_flow,
    unit_flow,
    weeding_flow,
)
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting
from omni.testing import PositionFactory, UserFactory, contact, holder
from omni.vertical_testing import assert_contract, assert_defaults_idempotent, assert_isolated, world

M = "historical_archives"
TODAY = timezone.localdate()


def setp(w, key, value):
    set_setting(M, key, value, actor=UserFactory(is_superuser=True), target_id=w.a.pk)


def lv(w, code):
    return DescriptionLevel.objects.get(entity=w.a, code=code)


def med(w, code):
    return MediumType.objects.get(entity=w.a, code=code)


def unit(w, code, title="Unité", level="fonds", parent=None, **kw):
    u = DescriptionUnit(entity=w.a, reference_code=code, title=title, level=lv(w, level), parent=parent, **kw)
    s.validate_unit(u)
    u.save()
    return u


@pytest.fixture
def w(db):
    w = world(M)
    w.creator = Creator.objects.create(entity=w.a, identifier="FR-PREF", name="Préfecture du Centre")
    w.fonds = unit(w, "1W", "Fonds de la préfecture", creator=w.creator, date_text="1950-1990",
                   date_start=dt.date(1950, 1, 1), date_end=dt.date(1990, 12, 31), extent="12 ml",
                   access_rule=AccessRule.objects.get(entity=w.a, code="open"))
    w.series = unit(w, "1W1", "Élections", "series", w.fonds, date_start=dt.date(1960, 1, 1),
                    date_end=dt.date(1970, 1, 1))
    w.cat = ReaderCategory.objects.get(entity=w.a, code="researcher")
    w.person = contact(w.a, "Marie Ngo Bassa", kind="person")
    w.reader = Reader(entity=w.a, contact=w.person, category=w.cat, rules_accepted=True, valid_until=None)
    s.validate_reader(w.reader)
    w.reader.save()
    return w


def make_file(w, u, content=b"archive content"):
    return s.add_digital_object(unit=u, filename="doc.pdf", content=content, mime_type="application/pdf",
                                actor=w.manager)


# ── Contract, defaults, isolation ────────────────────────────────────────────────────────────


def test_contract(w):
    assert_contract(M)


def test_defaults_idempotent_and_complete(w):
    assert_defaults_idempotent(M, w.a)
    families = set(MediumType.objects.filter(entity=w.a).values_list("family", flat=True))
    assert families == {c for c, _ in MediumType.Family.choices}
    assert MediumType.objects.get(entity=w.a, code="dvd_r").holds_data


def test_defaults_never_overwrite(w):
    MediumType.objects.filter(entity=w.a, code="cd_r").update(name="CD gravé maison", lifespan_years=7)
    from modules.historical_archives.defaults import install
    install(w.a)
    m = med(w, "cd_r")
    assert (m.name, m.lifespan_years) == ("CD gravé maison", 7)


def test_isolation(w):
    assert_isolated(w.api_b, f"{M}/units", w.fonds.pk)
    assert w.api_b.get(f"/api/v1/{M}/ead/{w.fonds.pk}").status_code in (403, 404)


def test_configuration_checks(w):
    from modules.historical_archives import settings as checks
    assert checks.has_levels(w.a.pk) and checks.has_access_rules(w.a.pk) and checks.has_media(w.a.pk)
    assert not checks.has_shelves(w.a.pk)


# ── SD05 Description ─────────────────────────────────────────────────────────────────────────


def test_rg01_child_level_lower_than_parent(w):
    with pytest.raises(ValidationError, match="RG01"):
        unit(w, "1W2", "Faux fonds", "fonds", w.fonds)


def test_rg01_root_must_be_fonds(w):
    with pytest.raises(ValidationError, match="RG01"):
        unit(w, "X1", "Série orpheline", "series")


def test_rg01_no_loop(w):
    w.fonds.parent = w.series
    with pytest.raises(ValidationError, match="RG01"):
        s.validate_unit(w.fonds)


def test_rg02_dates_within_parent(w):
    with pytest.raises(ValidationError, match="RG02"):
        unit(w, "1W3", "Hors bornes", "series", w.fonds, date_start=dt.date(1940, 1, 1))
    setp(w, "description.dates_within_parent", False)
    unit(w, "1W3", "Hors bornes", "series", w.fonds, date_start=dt.date(1940, 1, 1))


def test_rg03_open_on_inherited_and_default(w):
    g25 = AccessRule.objects.get(entity=w.a, code="g25")
    w.series.access_rule = g25
    s.validate_unit(w.series)
    assert w.series.open_on == dt.date(1995, 1, 1)
    w.series.save()
    setp(w, "description.dates_within_parent", False)
    child = unit(w, "1W1/1", "Dossier", "file", w.series, date_end=dt.date(2010, 5, 2))
    assert child.open_on == dt.date(2035, 5, 2)      # rule of the parent
    assert w.fonds.open_on is None                    # "open" rule: open at once


def test_rg03_death_basis(w):
    med_rule = AccessRule.objects.get(entity=w.a, code="medical")
    u = unit(w, "1W1/2", "Dossier médical", "file", w.series, access_rule=med_rule,
             reference_date=dt.date(2020, 3, 1))
    assert u.open_on == dt.date(2045, 3, 1)


def test_rg04_validate_requires_isad_elements(w):
    bare = DescriptionUnit.objects.create(entity=w.a, reference_code="2W", title="Sans date", level=lv(w, "fonds"))
    with pytest.raises(ValidationError, match="RG04"):
        unit_flow.run(bare, "validate", actor=w.manager)
    unit_flow.run(w.fonds, "validate", actor=w.manager)


def test_rg05_publish_order_and_personal_data(w):
    unit_flow.run(w.fonds, "validate", actor=w.manager)
    s.validate_unit(w.series)
    w.series.save()
    unit_flow.run(w.series, "validate", actor=w.manager)
    with pytest.raises(ValidationError, match="RG05"):
        unit_flow.run(w.series, "publish", actor=w.manager)     # parent not published
    unit_flow.run(w.fonds, "publish", actor=w.manager)
    DescriptionUnit.objects.filter(pk=w.series.pk).update(personal_data=True,
                                                          access_rule=AccessRule.objects.get(entity=w.a, code="g100"))
    w.series.refresh_from_db()
    with pytest.raises(ValidationError, match="RG05"):
        unit_flow.run(w.series, "publish", actor=w.manager)


def test_withdraw_cascades_to_children(w):
    for u in (w.fonds, w.series):
        u.refresh_from_db()
        unit_flow.run(u, "validate", actor=w.manager)
    unit_flow.run(w.fonds, "publish", actor=w.manager)
    unit_flow.run(w.series, "publish", actor=w.manager)
    w.fonds.refresh_from_db()
    unit_flow.run(w.fonds, "withdraw", actor=w.manager, data={"reason": "Erreur de communicabilité"})
    w.series.refresh_from_db()
    assert w.series.status == "withdrawn"


def test_finding_aid_and_terms(w):
    r = s.finding_aid(w.fonds)
    assert r["children"][0]["reference_code"] == "1W1"
    assert s.add_terms(w.fonds, w.manager, {"terms": "administration; minutes"})["added"] == 2
    with pytest.raises(ValidationError, match="RG06"):
        s.add_terms(w.fonds, w.manager, {"terms": "inconnu"})


# ── SD04 Accessions and transfers ─────────────────────────────────────────────────────────────


def test_rg07_deposit_needs_end_and_rg08_agreement(w):
    a = Accession(entity=w.a, method="deposit", date=TODAY, title="Archives familiales Ndzana")
    with pytest.raises(ValidationError, match="RG07"):
        s.validate_accession(a)
    a.deposit_until = TODAY + dt.timedelta(days=3650)
    s.validate_accession(a)
    a.save()
    w.fonds.accession = a
    w.fonds.save()
    accession_flow.run(a, "receive", actor=w.manager)
    with pytest.raises(ValidationError, match="RG08"):
        accession_flow.run(a, "process", actor=w.manager)
    Accession.objects.filter(pk=a.pk).update(agreement_signed=True)
    a.refresh_from_db()
    assert accession_flow.run(a, "process", actor=w.manager).status == "processed"


def test_accession_numbering_via_api(w):
    r = w.api.post(f"/api/v1/{M}/accessions", {"entity_id": w.a.pk, "method": "donation", "date": str(TODAY),
                                               "title": "Don Abega"}, format="json")
    assert r.status_code == 201, r.content
    assert r.json()["number"].startswith(f"ENT-{TODAY.year}-")


def _slip(w, digital=True):
    slip = s.new_slip(entity_id=w.a.pk, service="Direction des affaires générales", actor=w.manager,
                      creator=w.creator, parent_unit=w.series)
    s.add_slip_line(slip, title="Registre des délibérations 1965", date_range="1965", quantity=1, box_ref="B12")
    if digital:
        content = "%PDF fichier versé".encode()
        prov, ref = s.storage.save(w.a.pk, "test/versement.pdf", content, "application/pdf")
        s.add_slip_line(slip, title="Procès-verbal 1966", filename="pv.pdf", mime_type="application/pdf",
                        expected_sha256=hashlib.sha256(content).hexdigest(), provider=prov, storage_ref=ref)
    return slip


def test_rg09_rg10_rg12_transfer_cycle(w):
    slip = _slip(w)
    for step in ("receive", "check", "accept"):
        slip = slip_flow.run(slip, step, actor=w.manager)
    assert set(slip.lines.values_list("fixity", flat=True)) == {"ok"}
    slip = slip_flow.run(slip, "integrate", actor=w.manager)
    assert slip.accession is not None and slip.accession.method == "transfer"
    units = DescriptionUnit.objects.filter(parent=w.series)
    assert units.count() == 2 and all(u.level.code == "file" for u in units)
    assert DigitalObject.objects.filter(unit__parent=w.series, origin="transfer").count() == 1
    assert Carrier.objects.filter(unit__parent=w.series, medium_type__code="paper").count() == 1
    with pytest.raises(ValidationError, match="RG09"):
        s.add_slip_line(slip, title="Trop tard")


def test_rg09_empty_slip_not_received(w):
    slip = s.new_slip(entity_id=w.a.pk, service="DRH", actor=w.manager)
    with pytest.raises(ValidationError, match="RG09"):
        slip_flow.run(slip, "receive", actor=w.manager)


def test_rg11_mismatch_blocks_acceptance(w):
    slip = _slip(w)
    TransferLine.objects.filter(slip=slip, filename="pv.pdf").update(expected_sha256="0" * 64)
    slip = slip_flow.run(slip, "receive", actor=w.manager)
    slip = slip_flow.run(slip, "check", actor=w.manager)
    assert slip.lines.filter(fixity="mismatch").count() == 1
    with pytest.raises(ValidationError, match="RG11"):
        slip_flow.run(slip, "accept", actor=w.manager)
    setp(w, "transfer.accept_with_anomalies", True)
    slip_flow.run(slip, "accept", actor=w.manager)


def test_rg11_missing_line_ticked(w):
    slip = _slip(w, digital=False)
    line = slip.lines.get()
    slip = slip_flow.run(slip, "receive", actor=w.manager)
    slip = slip_flow.run(slip, "check", actor=w.manager, data={"missing_lines": [line.pk]})
    with pytest.raises(ValidationError, match="RG11"):
        slip_flow.run(slip, "accept", actor=w.manager)


def test_rg12_integrate_needs_parent(w):
    slip = _slip(w, digital=False)
    TransferSlip.objects.filter(pk=slip.pk).update(parent_unit=None)
    slip.refresh_from_db()
    for step in ("receive", "check", "accept"):
        slip = slip_flow.run(slip, step, actor=w.manager)
    with pytest.raises(ValidationError, match="RG12"):
        slip_flow.run(slip, "integrate", actor=w.manager)


def test_refuse_needs_reason_and_is_final(w):
    slip = _slip(w, digital=False)
    with pytest.raises(ValidationError):
        slip_flow.run(slip, "refuse", actor=w.manager)
    slip = slip_flow.run(slip, "refuse", actor=w.manager, data={"reason": "Hors périmètre"})
    with pytest.raises(InvalidTransition):
        slip_flow.run(slip, "receive", actor=w.manager)


def test_fetcher_extension_point(w):
    slip = s.new_slip(entity_id=w.a.pk, service="Courrier", source="import", actor=w.manager, parent_unit=w.series)
    data = b"contenu externe"
    s.add_slip_line(slip, title="Pièce", source_document="42", expected_sha256=hashlib.sha256(data).hexdigest())
    s.register_fetcher("import", lambda line: ("local", s.storage.save(w.a.pk, "t/x", data, "")[1],
                                               hashlib.sha256(data).hexdigest(), len(data)))
    try:
        slip = slip_flow.run(slip_flow.run(slip, "receive", actor=w.manager), "check", actor=w.manager)
        assert slip.lines.get().fixity == "ok"
    finally:
        s.FETCHERS.pop("import")


# ── SD03 Stores ──────────────────────────────────────────────────────────────────────────────


@pytest.fixture
def store(w):
    b = Building.objects.create(entity=w.a, code="b1", name="Dépôt central")
    room = Room.objects.create(entity=w.a, code="m1", name="Magasin 1", building=b, temperature_target=D("18"),
                               humidity_target=50)
    shelf = Shelf.objects.create(entity=w.a, code="r1", name="Rayonnage 1", room=room, length_m=D("0.25"))
    return room, shelf


def test_rg13_shelf_capacity(w, store):
    _room, shelf = store
    box = ContainerType.objects.get(entity=w.a, code="box10")
    for code in ("A1", "A2"):
        c = Container(entity=w.a, code=code, container_type=box, shelf=shelf)
        s.validate_container(c)
        c.save()
    third = Container(entity=w.a, code="a3", container_type=box, shelf=shelf)
    with pytest.raises(ValidationError, match="RG13"):
        s.validate_container(third)
    assert s.shelf_occupancy(shelf)["used_m"] == D("0.200")
    setp(w, "storage.block_when_full", False)
    s.validate_container(third)
    assert third.code == "A3"


def test_rg14_environment_alert(w, store):
    room, _shelf = store
    r = EnvironmentReading(entity=w.a, room=room, measured_at=timezone.now(), temperature=D("24"), humidity=50)
    s.validate_reading(r)
    assert r.out_of_range
    r2 = EnvironmentReading(entity=w.a, room=room, measured_at=timezone.now(), temperature=D("19"), humidity=53)
    s.validate_reading(r2)
    assert not r2.out_of_range


def test_cart_add_and_move(w, store):
    _room, shelf = store
    shelf2 = Shelf.objects.create(entity=w.a, code="r2", name="Rayonnage 2", room=shelf.room, length_m=D("5"))
    c = Container.objects.create(entity=w.a, code="C1", container_type=ContainerType.objects.get(entity=w.a,
                                                                                                 code="box10"))
    cart = Cart.objects.create(entity=w.a, name="Récolement", owner=w.manager)
    assert s.cart_add(cart, w.manager, {"container_ids": str(c.pk), "unit_ids": f"{w.fonds.pk}"})["added"] == 2
    assert s.cart_move(cart, w.manager, {"shelf_id": shelf2.pk})["moved"] == 1
    c.refresh_from_db()
    assert c.shelf_id == shelf2.pk
    assert s.cart_clear(cart, w.manager)["removed"] == 2


# ── SD06 Carriers and digital objects ─────────────────────────────────────────────────────────


def carrier(w, code="cd_r", year=None, **kw):
    c = Carrier(entity=w.a, unit=w.series, medium_type=med(w, code), made_year=year, **kw)
    s.validate_carrier(c)
    c.save()
    return c


def test_rg15_media_with_data_go_to_extraction(w):
    assert carrier(w, "vhs").extraction == "todo"
    assert carrier(w, "paper").extraction == "na"
    with pytest.raises(ValidationError, match="RG15"):
        carrier(w, "paper", year=3000)


def test_rg16_risk_reasons(w):
    old_cd = carrier(w, "cd_r", year=TODAY.year - 9)            # 10 years lifespan, 2 years horizon
    assert "lifespan" in s.risk_reasons(old_cd)
    assert "obsolete" in s.risk_reasons(old_cd)                 # CD-R: high risk, not extracted
    MediumType.objects.filter(pk=old_cd.medium_type_id).update(reader_available=False)
    old_cd.refresh_from_db()
    assert "no_reader" in s.risk_reasons(old_cd)
    assert any(r["carrier"] == old_cd.pk for r in s.carriers_at_risk(w.a.pk))
    make = s.add_digital_object(unit=w.series, filename="cd.iso", content=b"iso", mime_type="", actor=w.manager,
                                origin="extraction", carrier=old_cd)
    old_cd.refresh_from_db()
    assert old_cd.extraction == "done" and make.carrier_id == old_cd.pk
    assert "obsolete" not in s.risk_reasons(old_cd)


def test_extraction_failed_then_unreadable(w):
    c = carrier(w, "floppy35")
    assert s.extraction_failed(c, w.manager, {}).extraction == "failed"
    assert s.extraction_failed(c, w.manager, {"final": True}).extraction == "unreadable"
    assert "unreadable" in s.risk_reasons(c)


def test_rg17_upload_limit_and_format(w):
    o = make_file(w, w.series)
    assert o.sha256 == hashlib.sha256(b"archive content").hexdigest()
    assert o.file_format.code in ("pdf", "pdfa2")
    setp(w, "upload.max_mb", 1)
    with pytest.raises(ValidationError, match="RG17"):
        make_file(w, w.series, b"x" * (1024 * 1024 + 1))


def test_rg18_fixity(w):
    o = make_file(w, w.series)
    assert s.verify_fixity(o).ok
    DigitalObject.objects.filter(pk=o.pk).update(sha256="f" * 64)
    o.refresh_from_db()
    check = s.verify_fixity(o)
    assert not check.ok and DigitalObject.objects.get(pk=o.pk).fixity_ok is False


def test_upload_and_download_api(w):
    f = SimpleUploadedFile("photo.tif", b"II*\x00tiff", content_type="image/tiff")
    r = w.api.post(f"/api/v1/{M}/files/upload", {"unit_id": w.fonds.pk, "file": f}, format="multipart")
    assert r.status_code == 201, r.content
    dl = w.api.get(f"/api/v1/{M}/files/{r.json()['id']}/content")
    assert dl.status_code == 200 and dl.content == b"II*\x00tiff"
    assert w.api_nobody.get(f"/api/v1/{M}/files/{r.json()['id']}/content").status_code == 403


def test_rg19_preservation_migration(w):
    src = make_file(w, w.series)
    a = PreservationAction(entity=w.a, source=src, planned_on=TODAY)
    s.validate_preservation(a)
    a.save()
    with pytest.raises(ValidationError, match="RG19"):
        preservation_flow.run(a, "complete", actor=w.manager)
    res = make_file(w, w.series, b"pdfa version")
    a = preservation_flow.run(a, "complete", actor=w.manager, data={"result_id": res.pk})
    res.refresh_from_db()
    assert a.result_id == res.pk and res.origin == "migration" and res.derived_from_id == src.pk
    with pytest.raises(ValidationError, match="RG19"):
        s.validate_preservation(PreservationAction(entity=w.a, planned_on=TODAY))


# ── SD07 Conservation ─────────────────────────────────────────────────────────────────────────


def test_rg20_rg21_condition_and_treatment(w):
    c = carrier(w, "register")
    rep = ConditionReport(entity=w.a, carrier=c, date=TODAY, condition="critical", damage="Moisissures")
    s.validate_report(rep)
    rep.save()
    c.refresh_from_db()
    assert rep.priority == "urgent" and c.condition == "critical"
    t = Treatment.objects.create(entity=w.a, carrier=c, treatment_type=TreatmentType.objects.get(entity=w.a,
                                                                                               code="mould"),
                                 condition_after="fair")
    treatment_flow.run(t, "start", actor=w.manager)
    c.refresh_from_db()
    assert c.location_status == "workshop"
    t.refresh_from_db()
    treatment_flow.run(t, "finish", actor=w.manager)
    c.refresh_from_db()
    assert (c.location_status, c.condition) == ("in_place", "fair")


# ── SD08 Reading room ─────────────────────────────────────────────────────────────────────────


def request(w, u=None, **kw):
    q = ReadingRequest(entity=w.a, reader=w.reader, unit=u or w.fonds, wanted_on=TODAY, **kw)
    s.validate_request(q)
    q.save()
    return q


def test_rg22_reader_checks(w):
    assert w.reader.card_number.startswith("LEC-")
    Reader.objects.filter(pk=w.reader.pk).update(valid_until=TODAY - dt.timedelta(days=1))
    w.reader.refresh_from_db()
    with pytest.raises(ValidationError, match="RG22"):
        request(w)


def test_rg22_daily_limit(w):
    ReaderCategory.objects.filter(pk=w.cat.pk).update(daily_limit=1)
    w.reader.refresh_from_db()
    request(w)
    with pytest.raises(ValidationError, match="RG22"):
        request(w)


def test_rg23_closed_unit_needs_derogation_and_right(w):
    setp(w, "description.dates_within_parent", False)
    closed = unit(w, "1W1/9", "Dossier fermé", "file", w.series, date_end=TODAY,
                  access_rule=AccessRule.objects.get(entity=w.a, code="g50"))
    q = request(w, closed)
    with pytest.raises(ValidationError, match="RG23"):
        request_flow.run(q, "approve", actor=w.manager)
    ReadingRequest.objects.filter(pk=q.pk).update(derogation=True, derogation_ref="Arrêté 2026/14")
    q.refresh_from_db()
    agent = holder(PositionFactory(unit=w.unit, title="Agent de salle"), f"{M}.serve_readingrequest")
    with pytest.raises(ValidationError, match="RG23"):
        request_flow.run(q, "approve", actor=agent)
    assert request_flow.run(q, "approve", actor=w.manager).status == "approved"


def test_rg23_fragile_original_gives_surrogate(w):
    c = carrier(w, "register", condition="critical")
    q = request(w, w.series, carrier=c)
    with pytest.raises(ValidationError, match="RG23"):
        request_flow.run(q, "approve", actor=w.manager)
    make_file(w, w.series)
    q = request_flow.run(q, "approve", actor=w.manager)
    assert q.surrogate_only
    request_flow.run(q, "deliver", actor=w.manager)
    c.refresh_from_db()
    assert c.location_status == "in_place"


def test_reading_cycle_moves_carrier(w):
    c = carrier(w, "register")
    q = request(w, w.series, carrier=c)
    for step in ("approve", "deliver"):
        q = request_flow.run(q, step, actor=w.manager)
    c.refresh_from_db()
    assert c.location_status == "reading" and q.due_back > timezone.now()
    q = request_flow.run(q, "receive_back", actor=w.manager)
    c.refresh_from_db()
    assert c.location_status == "in_place" and q.returned_at


def test_reading_requires_permission(w):
    q = request(w)
    with pytest.raises(PermissionDenied):
        request_flow.run(q, "approve", actor=w.nobody)


def test_rg24_reproduction(w):
    rt = ReproductionType.objects.get(entity=w.a, code="photocopy")
    o = ReproductionOrder(entity=w.a, reader=w.reader, unit=w.fonds, reproduction_type=rt, pages=12)
    s.validate_reproduction(o)
    assert o.amount == D("1200")
    public = Reader.objects.create(entity=w.a, contact=w.person, category=ReaderCategory.objects.get(
        entity=w.a, code="public"), valid_until=TODAY, rules_accepted=True)
    with pytest.raises(ValidationError, match="RG24"):
        s.validate_reproduction(ReproductionOrder(entity=w.a, reader=public, unit=w.fonds, reproduction_type=rt))


# ── SD09 Loans, SD10 weeding ──────────────────────────────────────────────────────────────────


def test_rg25_loan_cycle(w):
    museum = contact(w.a, "Musée national", kind="company")
    loan = ExhibitionLoan(entity=w.a, borrower=museum, purpose="Exposition Indépendance", start=TODAY,
                          end=TODAY + dt.timedelta(days=400))
    with pytest.raises(ValidationError, match="RG25"):
        s.validate_loan(loan)
    loan.end = TODAY + dt.timedelta(days=60)
    s.validate_loan(loan)
    loan.save()
    c = carrier(w, "poster")
    LoanItem.objects.create(entity=w.a, loan=loan, carrier=c)
    loan = loan_flow.run(loan, "approve", actor=w.manager)
    with pytest.raises(ValidationError, match="RG25"):
        loan_flow.run(loan, "send", actor=w.manager)
    ExhibitionLoan.objects.filter(pk=loan.pk).update(agreement_signed=True, insured_value=D("5000000"))
    loan.refresh_from_db()
    loan = loan_flow.run(loan, "send", actor=w.manager)
    c.refresh_from_db()
    assert c.location_status == "loan"
    loan_flow.run(loan, "receive_back", actor=w.manager)
    c.refresh_from_db()
    assert c.location_status == "in_place"


def test_rg26_weeding_needs_visa(w):
    acc = Accession.objects.create(entity=w.a, date=TODAY, title="Versement DAG")
    wd = Weeding.objects.create(entity=w.a, accession=acc, description="Doubles", justification="Doublons")
    with pytest.raises(ValidationError, match="RG26"):
        weeding_flow.run(wd, "approve", actor=w.manager)
    Weeding.objects.filter(pk=wd.pk).update(visa_authority="Directeur des archives nationales",
                                            visa_reference="V-2026-03")
    wd.refresh_from_db()
    wd = weeding_flow.run(weeding_flow.run(wd, "approve", actor=w.manager), "destroy", actor=w.manager)
    assert wd.status == "done" and wd.done_at


# ── SD12 Interoperability, reports, daily task ────────────────────────────────────────────────


def test_rg27_ead_round_trip(w):
    w.series.scope_content = "Listes électorales et procès-verbaux."
    w.series.save()
    xml = interop.export_ead(w.fonds)
    assert b"<unitid>1W1</unitid>" in xml and b"scopecontent" in xml
    other = world(M)
    fonds_b = DescriptionUnit.objects.create(entity=other.a, reference_code="IMPORT", title="Réception",
                                             level=DescriptionLevel.objects.get(entity=other.a, code="fonds"))
    r = interop.import_ead(entity_id=other.a.pk, xml=xml.replace(b'level="fonds"', b'level="subfonds"'),
                           parent=fonds_b, actor=other.manager)
    assert r["created"] == 2
    series_b = DescriptionUnit.objects.get(entity=other.a, reference_code="1W1")
    assert series_b.scope_content == "Listes électorales et procès-verbaux."
    assert series_b.date_start == dt.date(1960, 1, 1)


def test_rg27_invalid_ead_rejected(w):
    with pytest.raises(ValidationError, match="RG27"):
        interop.import_ead(entity_id=w.a.pk, xml="<pas-ead/>", parent=None, actor=w.manager)
    with pytest.raises(ValidationError, match="RG27"):
        interop.import_ead(entity_id=w.a.pk, xml="<ead", parent=None, actor=w.manager)


def test_dublin_core_and_eac(w):
    xml = interop.export_dublin_core(DescriptionUnit.objects.filter(pk=w.fonds.pk))
    assert b"Fonds de la pr" in xml
    assert b"Pr\xc3\xa9fecture du Centre" in interop.export_eac(w.creator)
    assert w.api.get(f"/api/v1/{M}/ead/{w.fonds.pk}").status_code == 200


def test_reports_api(w):
    carrier(w, "vhs", year=1990)
    r = w.api.get(f"/api/v1/{M}/reports/carriers-at-risk?entity={w.a.pk}")
    assert r.status_code == 200 and r.json()["rows"]
    assert w.api.get(f"/api/v1/{M}/reports/holdings?entity={w.a.pk}").json()["rows"]["carriers"]["magnetic"] == 1
    assert w.api_nobody.get(f"/api/v1/{M}/reports/holdings?entity={w.a.pk}").status_code == 403


def test_daily_task(w):
    o = make_file(w, w.series)
    DigitalObject.objects.filter(pk=o.pk).update(fixity_checked_at=timezone.now() - dt.timedelta(days=400))
    Accession.objects.create(entity=w.a, method="deposit", date=TODAY, title="Dépôt",
                             deposit_until=TODAY + dt.timedelta(days=30))
    r = s.daily(entity_id=w.a.pk)
    assert r["fixity_checked"] == 1 and r["deposits_ending"] == 1


def test_status_not_writable_and_no_delete(w):
    r = w.api.patch(f"/api/v1/{M}/units/{w.fonds.pk}", {"status": "published"}, format="json")
    w.fonds.refresh_from_db()
    assert w.fonds.status == "draft"
    assert w.api.delete(f"/api/v1/{M}/units/{w.fonds.pk}").status_code == 409
    assert r.status_code in (200, 400)
