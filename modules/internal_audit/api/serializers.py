"""Read shapes of module 118. Working papers (RG11) and findings before the draft report stay with the team."""
from __future__ import annotations

from rest_framework import serializers

from ..models import Audit
from ..selectors import allowed_actions, audits, sees_findings, sees_working_papers


def _name(u) -> str | None:
    return (u.get_full_name() or u.username) if u else None


class AuditSerializer(serializers.ModelSerializer):
    entity_id = serializers.IntegerField(read_only=True)
    type_id = serializers.IntegerField(read_only=True)
    type_label = serializers.SerializerMethodField()
    area_id = serializers.IntegerField(read_only=True)
    area_label = serializers.SerializerMethodField()
    plan_year = serializers.IntegerField(source="plan.year", read_only=True, default=None)
    unit_name = serializers.CharField(source="unit.name", read_only=True, default=None)
    lead_id = serializers.IntegerField(read_only=True)
    lead_name = serializers.SerializerMethodField()
    auditee_id = serializers.IntegerField(read_only=True)
    auditee_name = serializers.SerializerMethodField()

    class Meta:
        model = Audit
        fields = ["id", "entity_id", "number", "type_id", "type_label", "area_id", "area_label", "plan_year",
                  "unit_name", "title", "status", "opinion", "lead_id", "lead_name", "auditee_id", "auditee_name",
                  "planned_start", "planned_end", "started_on", "drafted_on", "response_due_on", "issued_on",
                  "closed_on"]
        read_only_fields = fields

    def get_type_label(self, a):
        return a.type.label()

    def get_area_label(self, a):
        return a.area.label() if a.area_id else None

    def get_lead_name(self, a):
        return _name(a.lead)

    def get_auditee_name(self, a):
        return _name(a.auditee)


def _action(x, user, can_verify: bool) -> dict:
    return {"id": str(x.id), "description": x.description, "owner_id": x.owner_id, "owner": _name(x.owner),
            "due_on": x.due_on, "status": x.status, "implemented_on": x.implemented_on, "evidence": x.evidence,
            "verified_on": x.verified_on, "verified_by": _name(x.verified_by), "review_note": x.review_note,
            "can_implement": x.status == "open" and x.owner_id == user.pk,
            "can_verify": x.status == "implemented" and can_verify}


class AuditDetailSerializer(AuditSerializer):
    team = serializers.SerializerMethodField()
    checks = serializers.SerializerMethodField()
    findings = serializers.SerializerMethodField()
    notes = serializers.SerializerMethodField()
    working_papers = serializers.SerializerMethodField()
    allowed_actions = serializers.SerializerMethodField()

    class Meta(AuditSerializer.Meta):
        fields = [*AuditSerializer.Meta.fields, "plan_id", "unit_id", "objectives", "scope", "criteria",
                  "conclusion", "cancel_reason", "team", "checks", "findings", "notes", "working_papers",
                  "allowed_actions"]
        read_only_fields = fields

    def _user(self):
        return self.context["request"].user

    def get_team(self, a):
        return [{"id": u.pk, "name": _name(u)} for u in a.team.all()]

    def get_working_papers(self, a):
        return sees_working_papers(self._user(), a)

    def get_checks(self, a):
        if not sees_working_papers(self._user(), a):
            return []
        return [{"id": str(c.id), "order": c.order, "question": c.question, "reference": c.reference,
                 "result": c.result, "notes": c.notes, "tested_by": _name(c.tested_by), "tested_at": c.tested_at}
                for c in a.checks.select_related("tested_by")]

    def get_findings(self, a):
        user = self._user()
        if not sees_findings(user, a):
            return []
        can_verify = audits(user, a) and a.status in (Audit.Status.REPORTING, Audit.Status.ISSUED)
        return [{"id": str(f.id), "ref": f.ref, "title": f.title, "severity": f.severity, "condition": f.condition,
                 "criteria": f.criteria, "cause": f.cause, "effect": f.effect, "recommendation": f.recommendation,
                 "test_item_id": str(f.test_item_id) if f.test_item_id else None, "agreed": f.agreed,
                 "response": f.response,
                 "response_by": _name(f.response_by), "response_at": f.response_at, "nc_reference": f.nc_reference,
                 "actions": [_action(x, user, can_verify) for x in f.actions.select_related("owner", "verified_by")]}
                for f in a.findings.select_related("response_by")]

    def get_notes(self, a):
        return [{"id": str(n.id), "at": n.at, "author": _name(n.author), "text": n.text, "automatic": n.automatic}
                for n in a.notes.select_related("author")[:200]]

    def get_allowed_actions(self, a):
        return allowed_actions(self._user(), a)


def action_row(x, user) -> dict:
    a = x.finding.audit
    can_verify = audits(user, a) and a.status in (Audit.Status.REPORTING, Audit.Status.ISSUED)
    return {**_action(x, user, can_verify), "audit_id": str(a.id), "number": a.number, "audit_title": a.title,
            "finding_ref": x.finding.ref, "finding_title": x.finding.title, "severity": x.finding.severity}
