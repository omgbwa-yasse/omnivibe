from __future__ import annotations

from rest_framework import serializers

from ..models import Matter
from ..selectors import allowed_actions, sees_inside

INSIDE = ("jurisdiction_id", "claimed_amount", "provision_amount", "risk", "outcome_amount", "court_reference",
          "our_role", "next_review_on", "jurisdiction_label")


def _name(u) -> str | None:
    return (u.get_full_name() or u.username) if u else None


class MatterSerializer(serializers.ModelSerializer):
    """RG02/RG03 — a mere requester sees neither amounts nor risk (`inside` is false)."""
    entity_id = serializers.IntegerField(read_only=True)
    type_id = serializers.IntegerField(read_only=True)
    type_label = serializers.SerializerMethodField()
    owner_id = serializers.IntegerField(read_only=True)
    owner_name = serializers.SerializerMethodField()
    requester_name = serializers.SerializerMethodField()
    unit_name = serializers.CharField(source="unit.name", read_only=True, default=None)
    jurisdiction_id = serializers.IntegerField(read_only=True)
    jurisdiction_label = serializers.SerializerMethodField()
    inside = serializers.SerializerMethodField()
    allowed_actions = serializers.SerializerMethodField()

    class Meta:
        model = Matter
        fields = ["id", "entity_id", "number", "type_id", "type_label", "kind", "title", "status", "confidential",
                  "unit_name", "owner_id", "owner_name", "requester_name", "wanted_by",
                  "jurisdiction_id", "jurisdiction_label",
                  "court_reference", "our_role", "claimed_amount", "currency", "risk", "provision_amount",
                  "next_review_on", "outcome", "outcome_amount", "created_at", "closed_at", "inside",
                  "allowed_actions"]
        read_only_fields = fields

    def _user(self):
        return self.context["request"].user

    def get_type_label(self, m) -> str:
        return m.type.label()

    def get_owner_name(self, m) -> str | None:
        return _name(m.owner)

    def get_requester_name(self, m) -> str | None:
        return _name(m.requester)

    def get_jurisdiction_label(self, m) -> str | None:
        return m.jurisdiction.label() if m.jurisdiction_id else None

    def get_inside(self, m) -> bool:
        return sees_inside(self._user(), m)

    def get_allowed_actions(self, m) -> list[str]:
        return allowed_actions(self._user(), m)

    def to_representation(self, m):
        data = super().to_representation(m)
        if not data["inside"]:
            for f in INSIDE:
                data[f] = None
        return data


class MatterDetailSerializer(MatterSerializer):
    members = serializers.SerializerMethodField()
    parties = serializers.SerializerMethodField()
    notes = serializers.SerializerMethodField()
    hearings = serializers.SerializerMethodField()
    deadlines = serializers.SerializerMethodField()
    costs = serializers.SerializerMethodField()

    class Meta(MatterSerializer.Meta):
        fields = [*MatterSerializer.Meta.fields, "description", "advice", "summary", "status_reason", "members",
                  "parties", "notes", "hearings", "deadlines", "costs"]
        read_only_fields = fields

    def _inside(self, m) -> bool:
        return sees_inside(self._user(), m)

    def get_members(self, m) -> list[dict]:
        return [{"id": u.pk, "name": _name(u)} for u in m.members.all()] if self._inside(m) else []

    def get_parties(self, m) -> list[dict]:
        if not self._inside(m):
            return []
        return [{"id": str(p.id), "contact_id": str(p.contact_id), "name": p.contact.name, "role": p.role,
                 "note": p.note} for p in m.parties.select_related("contact")]

    def get_notes(self, m) -> list[dict]:
        qs = m.notes.select_related("author")
        if not self._inside(m):
            qs = qs.filter(internal=False)
        return [{"id": str(n.id), "at": n.at, "author": _name(n.author), "text": n.text, "internal": n.internal,
                 "automatic": n.automatic} for n in qs]

    def get_hearings(self, m) -> list[dict]:
        if not self._inside(m):
            return []
        return [{"id": str(h.id), "starts_at": h.starts_at, "kind": h.kind, "status": h.status, "room": h.room,
                 "jurisdiction": h.jurisdiction.label() if h.jurisdiction_id else None, "report": h.report,
                 "reason": h.reason} for h in m.hearings.select_related("jurisdiction")]

    def get_deadlines(self, m) -> list[dict]:
        if not self._inside(m):
            return []
        return [{"id": str(d.id), "title": d.title, "kind": d.kind, "due_on": d.due_on, "status": d.status,
                 "rule": d.rule.label() if d.rule_id else None, "start_on": d.start_on,
                 "owner": _name(d.owner), "done_on": d.done_on, "reason": d.reason}
                for d in m.deadlines.select_related("owner", "rule")]

    def get_costs(self, m) -> list[dict]:
        if not self._inside(m):
            return []
        return [{"id": str(c.id), "kind": c.kind, "amount": str(c.amount), "spent_on": c.spent_on,
                 "supplier": c.supplier.name if c.supplier_id else None, "reference": c.reference,
                 "label": c.label, "paid": c.paid} for c in m.costs.select_related("supplier")]


class OpenSerializer(serializers.Serializer):
    entity_id = serializers.IntegerField()
    type_id = serializers.IntegerField()
    title = serializers.CharField(max_length=200, allow_blank=True)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    unit_id = serializers.IntegerField(required=False, allow_null=True)
    owner_id = serializers.IntegerField(required=False, allow_null=True)
    confidential = serializers.BooleanField(required=False, default=False)
    jurisdiction_id = serializers.IntegerField(required=False, allow_null=True)
    court_reference = serializers.CharField(required=False, allow_blank=True, default="")
    our_role = serializers.CharField(required=False, default="other")
    claimed_amount = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    risk = serializers.CharField(required=False, default="possible")
    provision_amount = serializers.CharField(required=False, allow_blank=True, allow_null=True)


class AdviceSerializer(serializers.Serializer):
    entity_id = serializers.IntegerField()
    title = serializers.CharField(max_length=200, allow_blank=True)
    question = serializers.CharField(allow_blank=True)
    unit_id = serializers.IntegerField(required=False, allow_null=True)
    wanted_by = serializers.DateField(required=False, allow_null=True)
    confidential = serializers.BooleanField(required=False, default=False)
