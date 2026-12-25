"""Salary transfers. Public interfaces only: payroll.interface.net_to_pay, treasury.services.record_movement.

RG01 only a closed period is paid. RG02 each payslip with a positive net goes to the bank batch (bank account) or
the Mobile Money batch (number); when the employee has both, P03 decides; with neither, the line is « missing » and
paid by another means. RG03 preparing again replaces the draft batches; an executed batch is never changed.
RG04 the file is produced from the batch (CSV, SEPA pain.001.001.03, Mobile Money CSV); bank details appear only
in the file and to the holders of payroll.close. RG05 executing a batch records one outgoing treasury movement
(category salaries) on the chosen account, of the batch currency, idempotent on the batch."""
from __future__ import annotations

import csv
import datetime as dt
import io
import re
from decimal import Decimal
from xml.sax.saxutils import escape

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from modules.hr.models import Employee
from modules.payroll import interface as payroll
from modules.payroll.models import PayPeriod
from modules.treasury import services as treasury
from modules.treasury.defaults import install_defaults as install_treasury_defaults
from modules.treasury.models import CashAccount
from omni.core.permissions import has_perm
from omni.core.settings import get_setting

from .models import TransferBatch, TransferLine

NAME = "payroll_bank_transfer"
PERM = "payroll.close"


def _need(actor, perm: str, entity_id: int) -> None:
    if actor is not None and not has_perm(actor, perm, entity_id=entity_id):
        raise PermissionDenied(perm)


def reference(period: PayPeriod) -> str:
    pattern = str(get_setting(NAME, "reference", entity=period.entity_id) or "Salaire {MM}/{YYYY}")
    return pattern.replace("{MM}", f"{period.starts_on.month:02d}").replace("{YYYY}", str(period.starts_on.year))[:35]


@transaction.atomic
def prepare(*, actor, period: PayPeriod) -> dict:
    """RG01–RG03."""
    _need(actor, PERM, period.entity_id)
    if period.status != PayPeriod.Status.CLOSED:
        raise ValidationError({"period": ["Clôturez la période de paie avant de préparer les virements."]})
    if TransferBatch.objects.filter(period=period, state="executed").exists():
        raise ValidationError({"period": ["Un lot de cette période est déjà exécuté : il ne peut plus être refait."]})
    TransferLine.objects.filter(period=period).delete()
    TransferBatch.objects.filter(period=period).delete()
    prefer = get_setting(NAME, "prefer", entity=period.entity_id)
    ref = reference(period)
    batches: dict[str, TransferBatch] = {}
    for row in payroll.net_to_pay(period.pk):
        net = Decimal(row["net"])
        if net <= 0:
            continue
        e = Employee.objects.get(pk=row["employee_id"])
        bank, momo = (e.bank_account or "").strip(), (e.mobile_money or "").strip()
        channel = ("mobile_money" if (momo and (prefer == "mobile_money" or not bank)) else "bank") if (bank or momo) \
            else ""
        batch = None
        if channel:
            batch = batches.get(channel) or TransferBatch.objects.create(
                entity_id=period.entity_id, period=period, channel=channel, reference=ref,
                created_by=actor if getattr(actor, "pk", None) else None)
            batches[channel] = batch
        TransferLine.objects.create(batch=batch, period=period, employee=e, payslip_number=row["number"],
                                    name=e.full_name[:200], bank_name=e.bank_name if channel == "bank" else "",
                                    account=bank if channel == "bank" else momo, amount=net, missing=not channel)
    for b in batches.values():
        lines = b.lines.all()
        b.count, b.total = lines.count(), sum((ln.amount for ln in lines), Decimal(0))
        b.save(update_fields=["count", "total"])
    return summary(period)


def summary(period: PayPeriod) -> dict:
    missing = TransferLine.objects.filter(period=period, missing=True)
    return {"period_id": str(period.pk), "label": f"{period.starts_on:%m/%Y}", "status": period.status,
            "payment_date": period.payment_date.isoformat(),
            "batches": [{"id": b.pk, "channel": b.channel, "channel_label": str(b.get_channel_display()),
                         "state": b.state, "state_label": str(b.get_state_display()), "count": b.count,
                         "total": str(b.total), "reference": b.reference,
                         "exported_format": b.exported_format, "executed_on": b.executed_on.isoformat()
                         if b.executed_on else None, "account": b.account.name if b.account_id else ""}
                        for b in TransferBatch.objects.filter(period=period).select_related("account")],
            "missing": [{"employee_id": str(m.employee_id), "name": m.name, "amount": str(m.amount)} for m in missing]}


def _mask(account: str) -> str:
    return ("•" * max(0, len(account) - 4)) + account[-4:] if account else ""


def lines(batch: TransferBatch, *, actor=None, reveal: bool = False) -> list[dict]:
    if reveal:
        _need(actor, PERM, batch.entity_id)
    return [{"name": ln.name, "payslip": ln.payslip_number, "bank": ln.bank_name,
             "account": ln.account if reveal else _mask(ln.account), "amount": str(ln.amount)}
            for ln in batch.lines.all()]


def _digits(v: str) -> str:
    return re.sub(r"[^0-9A-Za-z]", "", v)


def file(batch: TransferBatch, *, actor, fmt: str = "") -> tuple[str, str, bytes]:
    """RG04 — (file name, content type, bytes)."""
    _need(actor, PERM, batch.entity_id)
    if not fmt:
        fmt = "momo" if batch.channel == "mobile_money" else get_setting(NAME, "bank_format", entity=batch.entity_id)
    period = batch.period
    stem = f"virements-{batch.channel}-{period.starts_on:%Y-%m}"
    if fmt == "sepa":
        if batch.channel != "bank":
            raise ValidationError({"format": ["Le format SEPA ne vaut que pour les virements bancaires."]})
        if batch.account_id is None:
            raise ValidationError({"account": ["Choisissez le compte bancaire à débiter (exécution) avant le SEPA."]})
        content = sepa(batch).encode("utf-8")
        mime, name = "application/xml", f"{stem}.xml"
    else:
        buf = io.StringIO()
        w = csv.writer(buf, delimiter=";")
        if fmt == "momo":
            w.writerow(["numero", "montant", "nom", "motif"])
            for ln in batch.lines.all():
                w.writerow([re.sub(r"\D", "", ln.account), f"{ln.amount:.0f}", ln.name, batch.reference])
        else:
            w.writerow(["beneficiaire", "banque", "compte", "montant", "devise", "motif"])
            for ln in batch.lines.all():
                w.writerow([ln.name, ln.bank_name, _digits(ln.account), f"{ln.amount:.2f}", batch.entity.currency,
                            batch.reference])
        content = ("\ufeff" + buf.getvalue()).encode("utf-8")       # BOM: opened right by spreadsheets
        mime, name = "text/csv", f"{stem}.csv"
    if batch.state == "draft":
        batch.state = "exported"
    batch.exported_at, batch.exported_format = timezone.now(), fmt
    batch.save(update_fields=["state", "exported_at", "exported_format"])
    return name, mime, content


def sepa(batch: TransferBatch) -> str:
    """pain.001.001.03 credit transfer, one payment information block."""
    now = timezone.now()
    debtor = batch.account
    msg = f"OMNI-{batch.pk}-{now:%Y%m%d%H%M%S}"
    tx = []
    for i, ln in enumerate(batch.lines.all(), start=1):
        tx.append(f"""<CdtTrfTxInf><PmtId><EndToEndId>{escape(ln.payslip_number or f'L{i}')}</EndToEndId></PmtId>"""
                  f"""<Amt><InstdAmt Ccy="{batch.entity.currency}">{ln.amount:.2f}</InstdAmt></Amt>"""
                  f"""<Cdtr><Nm>{escape(ln.name[:70])}</Nm></Cdtr><CdtrAcct><Id><IBAN>{_digits(ln.account)}</IBAN>"""
                  f"""</Id></CdtrAcct><RmtInf><Ustrd>{escape(batch.reference)}</Ustrd></RmtInf></CdtTrfTxInf>""")
    date = (batch.executed_on or batch.period.payment_date).isoformat()
    return ("""<?xml version="1.0" encoding="UTF-8"?>"""
            """<Document xmlns="urn:iso:std:iso:20022:tech:xsd:pain.001.001.03"><CstmrCdtTrfInitn>"""
            f"""<GrpHdr><MsgId>{msg}</MsgId><CreDtTm>{now:%Y-%m-%dT%H:%M:%S}</CreDtTm><NbOfTxs>{batch.count}</NbOfTxs>"""
            f"""<CtrlSum>{batch.total:.2f}</CtrlSum><InitgPty><Nm>{escape(batch.entity.name[:70])}</Nm></InitgPty></GrpHdr>"""
            f"""<PmtInf><PmtInfId>{msg}</PmtInfId><PmtMtd>TRF</PmtMtd><NbOfTxs>{batch.count}</NbOfTxs>"""
            f"""<CtrlSum>{batch.total:.2f}</CtrlSum><PmtTpInf><CtgyPurp><Cd>SALA</Cd></CtgyPurp></PmtTpInf>"""
            f"""<ReqdExctnDt>{date}</ReqdExctnDt><Dbtr><Nm>{escape(batch.entity.name[:70])}</Nm></Dbtr>"""
            f"""<DbtrAcct><Id><IBAN>{_digits(debtor.account_number)}</IBAN></Id></DbtrAcct>"""
            """<DbtrAgt><FinInstnId><Othr><Id>NOTPROVIDED</Id></Othr></FinInstnId></DbtrAgt>"""
            f"""<ChrgBr>SLEV</ChrgBr>{''.join(tx)}</PmtInf></CstmrCdtTrfInitn></Document>""")


@transaction.atomic
def set_account(*, actor, batch: TransferBatch, account: CashAccount) -> TransferBatch:
    _need(actor, PERM, batch.entity_id)
    if account.entity_id != batch.entity_id or account.closed_at:
        raise ValidationError({"account": ["Compte de trésorerie inconnu ou clôturé."]})
    want = "mobile_money" if batch.channel == "mobile_money" else "bank"
    if account.kind != want:
        raise ValidationError({"account": [f"Choisissez un compte de type « {want} »."]})
    batch.account = account
    batch.save(update_fields=["account"])
    return batch


@transaction.atomic
def execute(*, actor, batch: TransferBatch, account: CashAccount, on: dt.date | None = None) -> TransferBatch:
    """RG05."""
    _need(actor, PERM, batch.entity_id)
    _need(actor, "treasury.record_movements", batch.entity_id)
    if batch.state == "executed":
        return batch
    set_account(actor=actor, batch=batch, account=account)
    on = on or batch.period.payment_date
    install_treasury_defaults(batch.entity_id)  # the "salaries" category must exist (idempotent)
    batch.movement = treasury.record_movement(
        actor=None, account=account, date=on, amount=-batch.total, label=f"{batch.reference} ({batch.count})",
        category_code="salaries", reference=batch.reference, source=NAME, source_ref=str(batch.pk))
    batch.state, batch.executed_on = "executed", on
    batch.save(update_fields=["movement", "state", "executed_on", "account"])
    return batch
