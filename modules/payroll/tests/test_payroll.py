"""Module 32 — formulas, pack, computation, checks, validation (SoD1), closing, recall, takeover, import, API."""
import datetime as dt
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db.models import ProtectedError

from modules.attendance.models import OvertimeEntry, OvertimeRule
from modules.payroll import defaults, formula
from modules.payroll.guards import DeletionRefused
from modules.payroll.models import (
    Constant,
    Declaration,
    PayAnomaly,
    PayItem,
    PayPeriod,
    Payslip,
    VariableElement,
)
from modules.payroll.services import handlers, period, recall, references, variables
from modules.payroll.settings import has_registration
from omni.core.errors import InvalidTransition
from omni.core.permissions import PermissionDenied

from .conftest import api_as, month_back


def open_(p, n=3):
    start = month_back(n)
    return period.open_period(actor=p.clerk, entity_id=p.hq.pk, year=start.year, month=start.month)


def slip_of(per, employee):
    return Payslip.objects.get(period=per, employee=employee)


def line(slip, code):
    return slip.lines.get(code=code)


# ── F20 / T11 ───────────────────────────────────────────────────────────────────────────────
def test_t11_defaults_idempotent_and_c04(pay):
    assert PayItem.objects.filter(entity=pay.hq, is_system=True).count() == 26
    assert defaults.install(pay.hq.pk) == {}
    assert has_registration(pay.hq.pk)
    assert references.to_verify(pay.hq.pk)                 # VERIFY values listed (C06)


# ── F01 / RG03 / RG04 safe formulas ─────────────────────────────────────────────────────────
@pytest.mark.parametrize("text", ["__import__('os')", "salaire_base.real", "open('x')", "[1, 2]",
                                  "max(x=1)", "inconnu + 1", "lambda: 1"])
def test_rg04_unsafe_expressions_refused(text):
    with pytest.raises(formula.FormulaError):
        formula.parse(text)


def test_rg03_order_and_unknown_codes(pay):
    pvid = PayItem.objects.get(entity=pay.hq, code="PVID")
    with pytest.raises(ValidationError) as exc:
        references.check_version(pvid, {"amount": 'rub("IRPP") + const("NOPE")'})
    text = str(exc.value)
    assert "computation order" in text and "unknown code" in text


def test_f01_rg01_system_item_locked(pay):
    item = PayItem.objects.get(entity=pay.hq, code="SALBASE")
    with pytest.raises(ValidationError):
        references.add_version(actor=pay.pay_admin, item=item, data={"amount": "1", "valid_from": dt.date.today()})
    with pytest.raises((DeletionRefused, ProtectedError)):     # guard or protected reference
        item.delete()


# ── F10 / F11: computation on known figures ────────────────────────────────────────────────
def test_f10_computation_of_a_full_month(pay):
    per = open_(pay)
    out = period.calculate(actor=pay.clerk, period=per)
    assert out["payslips"] == 3
    s = slip_of(per, pay.alice)
    assert s.gross == Decimal("250000")
    assert line(s, "PVID").amount == Decimal("10500") and line(s, "PVID").employer_amount == Decimal("10500")
    assert line(s, "PF").employer_amount == Decimal("17500")
    assert line(s, "AT").employer_amount == Decimal("4375")
    assert line(s, "IRPP").amount == Decimal("12283")
    assert line(s, "CAC").amount == Decimal("1228")
    assert line(s, "CFC").amount == Decimal("2500") and line(s, "CFC").employer_amount == Decimal("3750")
    assert line(s, "FNE").employer_amount == Decimal("2500")
    assert line(s, "RAV").amount == Decimal("3250")
    assert line(s, "TDL").amount == Decimal("1500")
    assert s.net == Decimal("218739")
    assert s.employer_charges == Decimal("38625")
    assert "PVID_S" in line(s, "PVID").trace["used"]["const"]           # explainable (F11)
    assert per.__class__.objects.get(pk=per.pk).status == "calculated"


def test_f10_simulation_writes_nothing(pay):
    per = open_(pay)
    prime = PayItem.objects.get(entity=pay.hq, code="PRIME")
    res = period.simulate(actor=pay.clerk, employee=pay.alice, period=per,
                          overrides={prime.pk: {"quantity": None, "rate": None, "amount": Decimal("100000")}})
    assert res.gross == Decimal("350000")
    assert not Payslip.objects.exists()


def test_rg06_prorata_entry_in_the_month(pay):
    start = month_back(3)
    newcomer, _c = pay.hired("NOUVEAU", "Paul", start=start + dt.timedelta(days=15))
    per = open_(pay)
    period.calculate(actor=pay.clerk, period=per)
    s = slip_of(per, newcomer)
    present = (per.ends_on - (start + dt.timedelta(days=15))).days + 1
    assert s.paid_days == Decimal(min(30, present))
    assert line(s, "SALBASE").amount == (Decimal(250000) * Decimal(min(30, present)) / 30).quantize(Decimal(1))


def test_rg07_attendance_must_be_closed(pay):
    from omni.core.settings import set_setting
    set_setting("payroll", "import.require_closed_attendance", True, actor=pay.root, target_id=pay.hq.pk)
    per = open_(pay)
    with pytest.raises(ValidationError):
        period.calculate(actor=pay.clerk, period=per)


def test_rg08_one_open_period(pay):
    open_(pay)
    with pytest.raises(ValidationError):
        open_(pay, 2)


# ── F08: takeover of approved overtime ─────────────────────────────────────────────────────
def test_f08_overtime_taken_over(pay):
    per = open_(pay)
    rule = OvertimeRule.objects.get(entity=pay.hq, code="HS1")
    OvertimeEntry.objects.create(entity=pay.hq, employee=pay.alice, date=per.starts_on + dt.timedelta(days=3),
                                 rule=rule, minutes=120, status=OvertimeEntry.Status.APPROVED)
    period.calculate(actor=pay.clerk, period=per)
    v = VariableElement.objects.get(period=per, employee=pay.alice, item__code="HS1")
    assert v.source == "attendance" and v.quantity == Decimal("2.00")
    hourly = Decimal(250000) / (Decimal(40) * 52 / 12).quantize(Decimal("0.01"))
    assert line(slip_of(per, pay.alice), "HS1").amount == (2 * hourly * Decimal("1.2")).quantize(Decimal(1))
    with pytest.raises(ValidationError):                       # corrected at its source only
        variables.delete_variable(actor=pay.clerk, variable=v)


# ── F07 / S11: import with simulation ──────────────────────────────────────────────────────
def test_f07_import_simulation_then_real(pay):
    per = open_(pay)
    good = f"matricule;rubrique;quantite;taux;montant\n{pay.alice.number};PRIME;;;15000\n"
    out = variables.import_variables(actor=pay.clerk, period=per, content=good, dry_run=True)
    assert out["valid"] == 1 and out["created"] == 0 and not VariableElement.objects.exists()
    bad = good + "X999;PRIME;;;1\n" + f"{pay.alice.number};NOPE;;;1\n"
    out = variables.import_variables(actor=pay.clerk, period=per, content=bad, dry_run=False)
    assert len(out["errors"]) == 2 and out["created"] == 0
    out = variables.import_variables(actor=pay.clerk, period=per, content=good, dry_run=False)
    assert out["created"] == 1


# ── F12 / F13: checks, SoD1, closing ───────────────────────────────────────────────────────
def test_f12_anomalies_and_acknowledgement(pay):
    per = open_(pay)
    period.calculate(actor=pay.clerk, period=per)
    a05 = PayAnomaly.objects.filter(period=per, code="A05").first()
    assert a05 is not None and not a05.blocking                 # no CNPS number in the HR file
    with pytest.raises(ValidationError):
        period.acknowledge(actor=pay.clerk, anomaly=a05, note="")
    period.acknowledge(actor=pay.clerk, anomaly=a05, note="Immatriculation en cours")
    a08 = PayAnomaly.objects.filter(period=per, code="A08").first()
    assert a08 is not None and not a08.blocking                 # values of the pack still to verify


def test_rg14_blocking_anomaly_prevents_validation(pay):
    smig = Constant.objects.get(entity=pay.hq, code="SMIG")
    references.add_constant_value(actor=pay.pay_admin, constant=smig, value=Decimal("300000"),
                                  valid_from=month_back(4), source="Test")
    per = open_(pay)
    period.calculate(actor=pay.clerk, period=per)
    assert PayAnomaly.objects.filter(period=per, code="A03", blocking=True).exists()
    with pytest.raises(ValidationError):
        period.validate(actor=pay.pay_manager, period=per)


def test_f13_sod1_close_numbering_hash_declaration(pay, django_capture_on_commit_callbacks):
    per = open_(pay)
    period.calculate(actor=pay.pay_manager, period=per)
    with pytest.raises(ValidationError):                       # SoD1
        period.validate(actor=pay.pay_manager, period=per)
    with pytest.raises(PermissionDenied):
        period.validate(actor=pay.clerk, period=per)
    period.calculate(actor=pay.clerk, period=per)
    period.validate(actor=pay.pay_manager, period=per)
    with django_capture_on_commit_callbacks(execute=False) as callbacks:
        period.close(actor=pay.pay_manager, period=per)
    assert callbacks
    numbers = sorted(Payslip.objects.filter(period=per).values_list("number", flat=True))
    year = per.ends_on.year
    assert numbers == [f"BP-DLA-{year}-{n:06d}" for n in (1, 2, 3)]
    s = slip_of(per, pay.alice)
    assert s.content_hash == period.fingerprint(s)
    dipe = Declaration.objects.get(period=per, declaration_type__code="DIPE")
    assert Decimal(dipe.totals["I:IRPP"]) == sum(Decimal(r["I:IRPP"]) for r in dipe.rows)
    with pytest.raises(InvalidTransition):                    # RG13
        period.calculate(actor=pay.clerk, period=per)
    with pytest.raises(DeletionRefused):
        s.delete()


def close_month(pay, n=3):
    per = open_(pay, n)
    period.calculate(actor=pay.clerk, period=per)
    for a in PayAnomaly.objects.filter(period=per, blocking=False):
        period.acknowledge(actor=pay.clerk, anomaly=a, note="vu")
    period.validate(actor=pay.pay_manager, period=per)
    return period.close(actor=pay.pay_manager, period=per)


# ── F14: recall ─────────────────────────────────────────────────────────────────────────────
def test_f14_recall_carried_by_the_open_period(pay):
    first = close_month(pay)
    nxt = open_(pay, 2)
    period.calculate(actor=pay.clerk, period=nxt)
    irpp_before = line(slip_of(nxt, pay.alice), "IRPP").amount
    r = recall.create_recall(actor=pay.clerk, employee=pay.alice, origin=first,
                             changes=[{"item_code": "PRIME", "amount": "20000"}], reason="Prime oubliée")
    assert r.differences == {"PRIME": "20000"}
    period.calculate(actor=pay.clerk, period=nxt)
    s = slip_of(nxt, pay.alice)
    rec = s.lines.get(code="PRIME")
    assert rec.amount == Decimal("20000") and "recall" in rec.trace and str(first) in rec.label
    assert s.gross == Decimal("270000")
    assert line(s, "IRPP").amount > irpp_before                 # recomputed on the new bases
    assert line(slip_of(first, pay.alice), "SALBASE").amount == Decimal("250000")   # original intact
    with pytest.raises(ValidationError):
        recall.create_recall(actor=pay.clerk, employee=pay.alice, origin=first,
                             changes=[{"item_code": "IRPP", "amount": "1"}], reason="x")


# ── F15: exit confirmed ─────────────────────────────────────────────────────────────────────
def test_f15_exit_prepares_the_final_settlement(pay):
    per = open_(pay)
    exit_on = per.starts_on + dt.timedelta(days=9)
    pay.carol.left_on = exit_on
    pay.carol.status = "left"
    pay.carol.save(update_fields=["left_on", "status"])
    assert handlers.prepare_final(pay.carol, exit_on) == 1
    period.calculate(actor=pay.clerk, period=per)
    s = slip_of(per, pay.carol)
    assert s.kind == "final" and s.paid_days == Decimal(10)


# ── API, rights and privacy ────────────────────────────────────────────────────────────────
def test_api_rights_privacy_and_pdf(pay):
    per = close_month(pay)
    s = slip_of(per, pay.alice)
    r = api_as(pay.alice_user).get(f"/api/v1/payroll/me?entity={pay.hq.pk}")
    assert r.status_code == 200 and [x["id"] for x in r.json()["payslips"]] == [str(s.pk)]
    pdf = api_as(pay.alice_user).get(f"/api/v1/payroll/payslips/{s.pk}?as=pdf")
    assert pdf.status_code == 200 and pdf["Content-Type"] == "application/pdf"
    other = slip_of(per, pay.carol)
    assert api_as(pay.alice_user).get(f"/api/v1/payroll/payslips/{other.pk}").status_code == 404
    assert api_as(pay.pay_admin).get(f"/api/v1/payroll/payslips/{s.pk}").status_code == 404   # no amount
    assert api_as(pay.outsider).get(f"/api/v1/payroll/payslips/{s.pk}").status_code == 404
    cfg = api_as(pay.pay_admin).get(f"/api/v1/payroll/config?entity={pay.hq.pk}")
    assert cfg.status_code == 200 and cfg.json()["next_number"].endswith("000004")
    detail = api_as(pay.clerk).get(f"/api/v1/payroll/periods/{per.pk}").json()
    assert len(detail["payslips"]) == 3 and detail["status"] == "closed"
    ledger = api_as(pay.clerk).get(f"/api/v1/payroll/periods/{per.pk}/reports/ledger?as=csv")
    assert ledger.status_code == 200 and b"Salaire de base" in ledger.content
    dipe = Declaration.objects.get(period=per)
    assert api_as(pay.clerk).get(f"/api/v1/payroll/declarations/{dipe.pk}").status_code == 200


def test_api_import_and_client_item(pay):
    per = open_(pay)
    f = SimpleUploadedFile("v.csv", f"{pay.alice.number};PRIME;;;5000\n".encode(), content_type="text/csv")
    r = api_as(pay.clerk).post(f"/api/v1/payroll/periods/{per.pk}/import", {"file": f, "dry_run": "true"},
                               format="multipart")
    assert r.status_code == 200 and r.json()["valid"] == 1
    client = api_as(pay.pay_admin)
    bad = client.post("/api/v1/payroll/items", {"entity_id": pay.hq.pk, "code": "PANIER", "name": "Prime de panier",
                                                "kind": "earning", "order": 36, "amount": "__import__('os')"},
                      format="json")
    assert bad.status_code == 422 and not PayItem.objects.filter(code="PANIER").exists()
    ok = client.post("/api/v1/payroll/items", {"entity_id": pay.hq.pk, "code": "PANIER", "name": "Prime de panier",
                                               "kind": "earning", "order": 36, "amount": "montant",
                                               "bases": ["BRUT", "IMPOSABLE"]}, format="json")
    assert ok.status_code == 201
    assert PayPeriod.objects.filter(pk=per.pk, status="open").exists()
