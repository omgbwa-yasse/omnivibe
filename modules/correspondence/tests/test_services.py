"""Services: one test group per activity (A01–A10) and every forbidden transition of docs/05-etats.md."""
from __future__ import annotations

import datetime as dt

import pytest
from django.core.exceptions import ValidationError

from modules.correspondence.models import Mail
from modules.correspondence.services import mail as svc
from omni.core.errors import InvalidTransition

from .conftest import TODAY

S = Mail.Status


# ── A01 / A02 register ────────────────────────────────────────────────────────────────────
def test_a01_register_incoming_gets_chronological_number(town, register):
    first, second = register(), register()
    assert (first.number, second.number) == ("IN-2026-00001", "IN-2026-00002")
    assert first.status == S.REGISTERED and first.created_by == town.clerk


def test_a02_register_outgoing_has_its_own_sequence(town, register):
    register()
    out = register(direction="out")
    assert out.number == "OUT-2026-00001"


def test_a01_numbering_restarts_each_year(register):
    register()
    assert register(date=dt.date(2027, 1, 3)).number == "IN-2027-00001"


def test_a01_invalid_mail_does_not_consume_a_number(register):
    with pytest.raises(ValidationError) as e:
        register(subject="")
    assert "subject" in e.value.message_dict
    assert register().number == "IN-2026-00001"


def test_a01_correspondent_and_unit_must_belong_to_the_entity(town, register):
    with pytest.raises(ValidationError) as e:
        register(actor=town.chief, correspondent_id=town.foreign.id, assigned_unit_id=town.other_unit.id)
    assert "assigned_unit" in e.value.message_dict
    with pytest.raises(ValidationError) as e:
        register(correspondent_id=town.foreign.id)
    assert "correspondent" in e.value.message_dict
    assert Mail.objects.count() == 0


def test_a01_register_with_unit_assigns_at_once(town, register):
    mail = register(actor=town.chief, assigned_unit_id=town.tech.id, due_on=TODAY + dt.timedelta(days=10))
    assert mail.status == S.ASSIGNED and mail.assigned_unit == town.tech


def test_a02_outgoing_cannot_be_assigned(town, register):
    with pytest.raises(ValidationError):
        register(actor=town.chief, direction="out", assigned_unit_id=town.tech.id)


def test_a01_due_date_cannot_precede_mail_date(register):
    with pytest.raises(ValidationError) as e:
        register(due_on=TODAY - dt.timedelta(days=1))
    assert "__all__" in e.value.message_dict or "due_on" in e.value.message_dict


# ── A03 / A04 / A05 ───────────────────────────────────────────────────────────────────────
def test_a03_assign_moves_to_assigned(town, register):
    mail = svc.assign_mail(mail=register(), unit_id=town.tech.id, actor=town.chief)
    assert (mail.status, mail.assigned_unit_id) == (S.ASSIGNED, town.tech.id)


def test_a04_reassign_from_in_progress(town, assigned):
    svc.start_mail(mail=assigned, actor=town.head_tech)
    mail = svc.assign_mail(mail=assigned, unit_id=town.finance.id, actor=town.chief)
    assert (mail.status, mail.assigned_unit_id) == (S.ASSIGNED, town.finance.id)


def test_a04_reassign_to_same_unit_is_refused(town, assigned):
    with pytest.raises(ValidationError):
        svc.assign_mail(mail=assigned, unit_id=town.tech.id, actor=town.chief)


def test_a05_set_due_date(town, assigned):
    mail = svc.set_due_date(mail=assigned, due_on=TODAY + dt.timedelta(days=5), actor=town.chief)
    assert mail.due_on == TODAY + dt.timedelta(days=5)


# ── A06 / A07 / A08 / A09 ─────────────────────────────────────────────────────────────────
def test_a06_start(town, assigned):
    assert svc.start_mail(mail=assigned, actor=town.head_tech).status == S.IN_PROGRESS


def test_a07_answer_creates_linked_outgoing_and_marks_original(town, assigned):
    reply = svc.answer_mail(mail=assigned, actor=town.head_tech, subject="Re: Budget 2027")
    assigned.refresh_from_db()
    assert reply.direction == "out" and reply.number == "OUT-2026-00001"
    assert reply.in_reply_to == assigned and reply.correspondent_id == assigned.correspondent_id
    assert assigned.status == S.ANSWERED


def test_a07_answer_belongs_to_the_answering_unit(town, assigned):
    """Found by the web journey: a unit-scoped head must see and close the answer they wrote."""
    from modules.correspondence.selectors import allowed_actions, visible_mails
    reply = svc.answer_mail(mail=assigned, actor=town.head_tech, subject="Re")
    assert reply.assigned_unit_id == town.tech.id
    assert visible_mails(town.head_tech).filter(pk=reply.pk).exists()
    assert "close" in allowed_actions(town.head_tech, reply)
    assert svc.close_mail(mail=reply, actor=town.head_tech).status == S.CLOSED


def test_a07_answer_only_once(town, assigned):
    svc.answer_mail(mail=assigned, actor=town.head_tech, subject="Re 1")
    with pytest.raises(InvalidTransition):
        svc.answer_mail(mail=assigned, actor=town.head_tech, subject="Re 2")


def test_a08_close_incoming_after_answer(town, assigned):
    svc.answer_mail(mail=assigned, actor=town.head_tech, subject="Re")
    mail = svc.close_mail(mail=assigned, actor=town.head_tech)
    assert mail.status == S.CLOSED and mail.closed_at is not None


def test_a08_close_outgoing_once_sent(town, register):
    out = register(direction="out")
    assert svc.close_mail(mail=out, actor=town.chief).status == S.CLOSED


def test_a09_dismiss_requires_a_reason(town, register):
    mail = register()
    with pytest.raises(ValidationError):
        svc.dismiss_mail(mail=mail, reason="  ", actor=town.chief)
    mail = svc.dismiss_mail(mail=mail, reason="Publicité", actor=town.chief)
    assert (mail.status, mail.dismissal_reason) == (S.DISMISSED, "Publicité")


# ── A10 update ────────────────────────────────────────────────────────────────────────────
def test_a10_update_correctable_fields(town, register):
    mail = svc.update_mail(mail=register(), actor=town.clerk,
                           changes={"subject": "Budget primitif 2027", "priority": "urgent"})
    assert (mail.subject, mail.priority) == ("Budget primitif 2027", "urgent")


@pytest.mark.parametrize("field,value", [("number", "IN-2026-99999"), ("date", "2026-01-01"),
                                         ("direction", "out"), ("status", "closed")])
def test_a10_register_fields_are_locked(town, register, field, value):
    mail = register()
    with pytest.raises(ValidationError) as e:
        svc.update_mail(mail=mail, actor=town.clerk, changes={field: value})
    assert field in e.value.message_dict
    mail.refresh_from_db()
    assert mail.number == "IN-2026-00001" and mail.status == S.REGISTERED


# ── Forbidden transitions (docs/05-etats.md) ──────────────────────────────────────────────
def _to(state: str, town, register) -> Mail:
    mail = register()
    if state == S.REGISTERED:
        return mail
    svc.assign_mail(mail=mail, unit_id=town.tech.id, actor=town.chief)
    if state == S.ASSIGNED:
        return Mail.objects.get(pk=mail.pk)
    if state == S.IN_PROGRESS:
        return svc.start_mail(mail=mail, actor=town.head_tech)
    if state == S.ANSWERED:
        svc.answer_mail(mail=mail, actor=town.head_tech, subject="Re")
        return Mail.objects.get(pk=mail.pk)
    if state == S.CLOSED:
        svc.answer_mail(mail=mail, actor=town.head_tech, subject="Re")
        return svc.close_mail(mail=mail, actor=town.head_tech)
    return svc.dismiss_mail(mail=Mail.objects.get(pk=mail.pk), reason="x", actor=town.chief)


def _do(action: str, mail: Mail, town):
    return {
        "assign": lambda: svc.assign_mail(mail=mail, unit_id=town.finance.id, actor=town.chief),
        "start": lambda: svc.start_mail(mail=mail, actor=town.head_tech),
        "answer": lambda: svc.answer_mail(mail=mail, actor=town.head_tech, subject="Re"),
        "close": lambda: svc.close_mail(mail=mail, actor=town.chief),
        "dismiss": lambda: svc.dismiss_mail(mail=mail, reason="x", actor=town.chief),
        "update": lambda: svc.update_mail(mail=mail, actor=town.chief, changes={"subject": "x"}),
        "set_due_date": lambda: svc.set_due_date(mail=mail, due_on=None, actor=town.chief),
    }[action]()


FORBIDDEN = (
    [(state, a) for state in (S.CLOSED, S.DISMISSED)
     for a in ("assign", "start", "answer", "close", "dismiss", "update", "set_due_date")]
    + [(S.REGISTERED, "start"), (S.REGISTERED, "answer"), (S.REGISTERED, "close"),
       (S.ANSWERED, "start"), (S.ANSWERED, "assign"), (S.ANSWERED, "dismiss"), (S.ANSWERED, "set_due_date"),
       (S.ASSIGNED, "close")]
)


@pytest.mark.parametrize("state,action", FORBIDDEN)
def test_forbidden_transition(town, register, state, action):
    mail = _to(state, town, register)
    with pytest.raises(InvalidTransition):
        _do(action, mail, town)
    assert Mail.objects.get(pk=mail.pk).status == state


@pytest.mark.parametrize("action", ["assign", "start", "answer", "dismiss"])
def test_forbidden_on_outgoing(town, register, action):
    out = register(direction="out")
    with pytest.raises(InvalidTransition):
        _do(action, out, town)


# ── Integration with module 9 ─────────────────────────────────────────────────────────────
def test_contact_merge_moves_the_mail_to_the_kept_contact(town, register):
    """Contacts merges without knowing this module: references are found through Django relations."""
    from modules.contacts.services import contact as contacts
    from omni.core.models import Grant
    from omni.core.models import Position as Pos
    Grant.objects.create(position=Pos.objects.get(title="Secrétaire général"), permission="contacts.merge_contact")
    dup = contacts.create_contact(actor=town.chief, entity_id=town.hall.id, kind="company",
                                  name="MINISTERE DE LA DECENTRALISATION", allow_duplicate=True) \
        if False else None  # created below without rights checks on contacts.add_contact
    from omni.testing import contact
    dup = contact(town.hall, "MINISTERE DE LA DECENTRALISATION")
    mail = register(correspondent_id=dup.id)
    contacts.merge_contacts(keep=town.ministry, absorbed=dup, actor=town.chief)
    mail.refresh_from_db()
    assert mail.correspondent_id == town.ministry.pk


def test_archived_contact_cannot_receive_new_mail(town, register):
    from django.utils import timezone
    town.ministry.archived_at = timezone.now()
    town.ministry.save(update_fields=["archived_at"])
    with pytest.raises(ValidationError) as e:
        register()
    assert "correspondent" in e.value.message_dict
