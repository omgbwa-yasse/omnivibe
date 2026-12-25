"""Services: one group per activity (A01–A06) and every forbidden transition of docs/05-etats.md."""
from __future__ import annotations

import pytest
from django.core.exceptions import ValidationError

from modules.contacts.models import Contact, normalize_name, phone_digits
from modules.contacts.selectors import find_duplicates
from modules.contacts.services import contact as svc
from omni.core.errors import InvalidTransition


def test_search_keys():
    assert normalize_name("  Ministère  des Finances. ") == "ministere des finances"
    assert phone_digits("+237 (222) 23-00-00") == "237222230000"


# ── A01 / A02 ─────────────────────────────────────────────────────────────────────────────
def test_a01_create_person_attached_to_organization(book):
    p = book.make("Jean Mbarga", company_id=book.ministry.id, job_title="Directeur", tags=["État"])
    assert (p.company, p.state, p.created_by) == (book.ministry, "active", book.admin)
    assert p.normalized_name == "jean mbarga"


def test_a01_name_is_required_and_country_uppercased(book):
    with pytest.raises(ValidationError) as e:
        book.make("   ")
    assert "name" in e.value.message_dict
    assert book.make("Paul Etoundi", country="cm").country == "CM"


def test_a01_only_a_person_belongs_to_an_active_organization(book):
    with pytest.raises(ValidationError) as e:
        book.make("Filiale", "company", company_id=book.ministry.id)
    assert "company" in e.value.message_dict
    with pytest.raises(ValidationError):
        book.make("Jean", company_id=book.marie.id)  # a person is not an organization
    svc.archive_contact(contact=book.ministry, actor=book.admin)
    with pytest.raises(ValidationError):
        book.make("Jean", company_id=book.ministry.id)  # archived organization


@pytest.mark.parametrize("kw", [
    {"name": "MINISTERE DES FINANCES"},                                   # same normalized name
    {"name": "Minfi", "email": "CONTACT@minfi.example.cm"},               # same email
    {"name": "Minfi", "phone": "(237) 222-23-00-00"},                     # same phone digits
])
def test_a02_possible_duplicate_is_refused_until_confirmed(book, kw):
    with pytest.raises(ValidationError) as e:
        book.make(kind="company", **kw)
    assert e.value.message_dict["duplicate_of"] == [str(book.ministry.id)]
    assert book.make(kind="company", allow_duplicate=True, **kw).pk != book.ministry.pk


def test_a02_duplicates_ignore_archived_and_other_entities(book):
    book.make("Ministère des Finances", "company", entity=book.other, actor=book.outsider)
    assert find_duplicates(entity_id=book.hall.id, name="ministere des finances") == [book.ministry]
    svc.archive_contact(contact=book.ministry, actor=book.admin)
    assert find_duplicates(entity_id=book.hall.id, name="ministere des finances") == []


# ── A03 ───────────────────────────────────────────────────────────────────────────────────
def test_a03_update(book):
    c = svc.update_contact(contact=book.marie, actor=book.agent, changes={"phone": "+237 600 00 00 01"})
    assert (c.phone, c.phone_digits) == ("+237 600 00 00 01", "237600000001")


@pytest.mark.parametrize("field,value", [("kind", "company"), ("entity_id", 2), ("archived_at", "2026-01-01"),
                                         ("merged_into_id", None)])
def test_a03_locked_fields(book, field, value):
    with pytest.raises(ValidationError) as e:
        svc.update_contact(contact=book.marie, actor=book.agent, changes={field: value})
    assert field in e.value.message_dict


def test_a03_journal_keeps_field_names_not_personal_values(book):
    from omni.core.audit import history
    svc.update_contact(contact=book.marie, actor=book.agent, changes={"phone": "+237 600 00 00 01"})
    entry = history(book.marie).first()
    assert entry.action == "contact.updated" and entry.data == {"fields": ["phone"]}


# ── A04 / A05 ─────────────────────────────────────────────────────────────────────────────
def test_a04_archive_and_a05_restore(book):
    c = svc.archive_contact(contact=book.marie, actor=book.admin)
    assert c.state == "archived" and c.archived_at
    assert svc.restore_contact(contact=c, actor=book.admin).state == "active"


def test_a04_organization_with_active_people_is_not_archived(book):
    book.make("Jean", company_id=book.ministry.id)
    with pytest.raises(ValidationError):
        svc.archive_contact(contact=book.ministry, actor=book.admin)


# ── A06 merge ─────────────────────────────────────────────────────────────────────────────
def test_a06_merge_moves_people_fills_blanks_and_archives_the_absorbed(book):
    dup = book.make("MINISTERE DES FINANCES", "company", allow_duplicate=True, city="Yaoundé", tags=["État"])
    person = book.make("Jean", company_id=dup.id)
    keep = svc.merge_contacts(keep=book.ministry, absorbed=dup, actor=book.admin)
    dup.refresh_from_db()
    person.refresh_from_db()
    assert person.company_id == keep.pk
    assert keep.city == "Yaoundé" and keep.tags == ["État"]
    assert keep.email == "contact@minfi.example.cm"  # kept values are never overwritten
    assert (dup.state, dup.merged_into_id) == ("merged", keep.pk)


def test_a06_merge_chain_points_to_the_final_record(book):
    a = book.make("Minfi A", "company", allow_duplicate=True)
    b = book.make("Minfi B", "company", allow_duplicate=True)
    svc.merge_contacts(keep=a, absorbed=b, actor=book.admin)
    svc.merge_contacts(keep=book.ministry, absorbed=a, actor=book.admin)
    b.refresh_from_db()
    assert b.merged_into_id == book.ministry.pk


@pytest.mark.parametrize("case", ["self", "kind", "entity"])
def test_a06_merge_rules(book, case):
    other = {
        "self": lambda: book.ministry,
        "kind": lambda: book.marie,
        "entity": lambda: book.make("Minfi", "company", entity=book.other, actor=book.outsider),
    }[case]()
    with pytest.raises(ValidationError):
        svc.merge_contacts(keep=book.ministry, absorbed=other, actor=book.admin)


# ── Forbidden transitions ─────────────────────────────────────────────────────────────────
def _archived(book):
    return svc.archive_contact(contact=book.marie, actor=book.admin)


def _merged(book):
    dup = book.make("Marie NGO BASSA", allow_duplicate=True)
    svc.merge_contacts(keep=book.marie, absorbed=dup, actor=book.admin)
    return Contact.objects.get(pk=dup.pk)


@pytest.mark.parametrize("state", ["archived", "merged"])
@pytest.mark.parametrize("action", ["update", "archive", "merge_as_absorbed", "merge_as_kept"])
def test_forbidden_on_inactive(book, state, action):
    c = (_archived if state == "archived" else _merged)(book)
    other = book.make("Quelqu'un d'autre")
    run = {
        "update": lambda: svc.update_contact(contact=c, actor=book.admin, changes={"city": "Kribi"}),
        "archive": lambda: svc.archive_contact(contact=c, actor=book.admin),
        "merge_as_absorbed": lambda: svc.merge_contacts(keep=other, absorbed=c, actor=book.admin),
        "merge_as_kept": lambda: svc.merge_contacts(keep=c, absorbed=other, actor=book.admin),
    }[action]
    with pytest.raises(InvalidTransition):
        run()


@pytest.mark.parametrize("make", ["active", "merged"])
def test_forbidden_restore(book, make):
    c = book.marie if make == "active" else _merged(book)
    with pytest.raises(InvalidTransition):
        svc.restore_contact(contact=c, actor=book.admin)
