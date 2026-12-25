"""Serializers: input validation and output shape. Times are read and written in the entity's zone (RG11)."""
from __future__ import annotations

import datetime as dt

from django.utils import timezone
from django.utils.translation import gettext as _
from rest_framework import serializers

from ..models import Calendar, Event, EventCategory, EventParticipant
from ..selectors import allowed_actions, can_see_detail
from ..settings import tz


class LocalDateTimeField(serializers.DateTimeField):
    """Naive input = wall time of the entity (P11); output in the entity's zone with its offset."""

    def _zone(self):
        entity_id = self.context.get("entity_id")
        if not entity_id:
            return None
        zones = self.context.setdefault("_zones", {})  # type: ignore[attr-defined]  # one lookup per response
        if entity_id not in zones:
            zones[entity_id] = tz(int(entity_id))
        return zones[entity_id]

    def to_internal_value(self, value):
        if isinstance(value, dt.datetime):
            parsed = value
        else:
            try:
                parsed = dt.datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
            except ValueError:
                self.fail("invalid", format="YYYY-MM-DDThh:mm")
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=self._zone() or timezone.get_current_timezone())
        return parsed

    def to_representation(self, value):
        zone = self._zone()
        return value.astimezone(zone).isoformat() if zone else value.isoformat()


class CategorySerializer(serializers.ModelSerializer):
    label = serializers.SerializerMethodField()  # type: ignore[assignment]

    class Meta:
        model = EventCategory
        fields = ["id", "code", "label", "labels", "color", "counts_as_busy", "order", "is_active"]

    def get_label(self, obj) -> str:
        return obj.label()


class CalendarSerializer(serializers.ModelSerializer):
    owner_name = serializers.SerializerMethodField()
    can_write = serializers.SerializerMethodField()

    class Meta:
        model = Calendar
        fields = ["id", "entity_id", "kind", "name", "color", "visibility", "is_active", "owner_user_id",
                  "owner_unit_id", "owner_name", "can_write"]

    def get_owner_name(self, c) -> str:
        if c.owner_user_id:
            return c.owner_user.get_full_name() or c.owner_user.get_username()
        return c.owner_unit.name if c.owner_unit_id else ""

    def get_can_write(self, c) -> bool:
        from ..services.calendar import can_write
        return can_write(self.context["request"].user, c)


class CalendarCreateSerializer(serializers.Serializer):
    entity_id = serializers.IntegerField()
    kind = serializers.ChoiceField(choices=[Calendar.Kind.UNIT, Calendar.Kind.ENTITY])
    unit_id = serializers.IntegerField(required=False, allow_null=True)
    name = serializers.CharField(max_length=120)
    color = serializers.CharField(max_length=7, default="#2563eb")
    visibility = serializers.ChoiceField(choices=Calendar.Visibility.choices, required=False)


class CalendarUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120, required=False)
    color = serializers.CharField(max_length=7, required=False)
    visibility = serializers.ChoiceField(choices=Calendar.Visibility.choices, required=False)


class ParticipantSerializer(serializers.ModelSerializer):
    name = serializers.SerializerMethodField()

    class Meta:
        model = EventParticipant
        fields = ["id", "user_id", "name", "external_email", "response", "comment", "answered_at"]

    def get_name(self, p) -> str:
        return (p.user.get_full_name() or p.user.get_username()) if p.user_id else p.external_name


class EventSerializer(serializers.ModelSerializer):
    """List shape. Private events of others are reduced to a busy slot (RG13) — by the API, not the screen."""
    start = LocalDateTimeField()
    end = LocalDateTimeField()
    calendar_name = serializers.CharField(source="calendar.name", read_only=True)
    color = serializers.SerializerMethodField()
    masked = serializers.SerializerMethodField()
    my_response = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = ["id", "entity_id", "calendar_id", "calendar_name", "color", "title", "location", "category_id",
                  "start", "end", "all_day", "status", "visibility", "organizer_id", "masked", "my_response"]

    def _detail(self, ev) -> bool:
        cache = self.context.setdefault("_detail", {})  # type: ignore[attr-defined]
        if ev.pk not in cache:
            cache[ev.pk] = can_see_detail(self.context["request"].user, ev)
        return cache[ev.pk]

    def get_color(self, ev) -> str:
        return ev.category.color if ev.category_id and self._detail(ev) else ev.calendar.color

    def get_masked(self, ev) -> bool:
        return not self._detail(ev)

    def get_my_response(self, ev) -> str | None:
        uid = self.context["request"].user.pk
        return next((p.response for p in ev.participants.all() if p.user_id == uid), None)

    def to_representation(self, ev):
        self.context["entity_id"] = ev.entity_id
        data = super().to_representation(ev)
        if data["masked"]:
            data.update(title=_("Busy"), location="", category_id=None)
        return data


class EventDetailSerializer(EventSerializer):
    organizer_name = serializers.SerializerMethodField()
    participants = serializers.SerializerMethodField()
    allowed_actions = serializers.SerializerMethodField()
    my_reminders = serializers.SerializerMethodField()

    class Meta(EventSerializer.Meta):
        fields = [*EventSerializer.Meta.fields, "description", "cancel_reason", "cancelled_at", "organizer_name",
                  "participants", "allowed_actions", "my_reminders", "created_at", "updated_at"]

    def get_organizer_name(self, ev) -> str:
        return ev.organizer.get_full_name() or ev.organizer.get_username()

    def get_participants(self, ev) -> list:
        if not self._detail(ev):
            return []
        return list(ParticipantSerializer(ev.participants.all(), many=True).data)

    def get_allowed_actions(self, ev) -> list[str]:
        return allowed_actions(self.context["request"].user, ev)

    def get_my_reminders(self, ev) -> list[int]:
        uid = self.context["request"].user.pk
        return sorted(r.minutes_before for r in ev.reminders.all() if r.user_id == uid)

    def to_representation(self, ev):
        data = super().to_representation(ev)
        if data["masked"]:
            data.update(description="", cancel_reason="")
        return data


class ExternalSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120)
    email = serializers.EmailField(required=False, allow_blank=True, default="")


class EventWriteSerializer(serializers.Serializer):
    entity_id = serializers.IntegerField(required=False)
    calendar_id = serializers.UUIDField(required=False, allow_null=True)
    title = serializers.CharField(max_length=200, allow_blank=True, required=False)
    description = serializers.CharField(max_length=5000, allow_blank=True, required=False)
    location = serializers.CharField(max_length=200, allow_blank=True, required=False)
    category_id = serializers.IntegerField(required=False, allow_null=True)
    start = LocalDateTimeField(required=False)
    end = LocalDateTimeField(required=False)
    all_day = serializers.BooleanField(required=False)
    visibility = serializers.ChoiceField(choices=Event.Visibility.choices, required=False)
    tentative = serializers.BooleanField(required=False, default=False)
    participants = serializers.ListField(child=serializers.IntegerField(), required=False)
    externals = ExternalSerializer(many=True, required=False)
    reminders = serializers.ListField(child=serializers.IntegerField(min_value=0), required=False)


class CancelSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500, allow_blank=True)


class AnswerSerializer(serializers.Serializer):
    response = serializers.ChoiceField(choices=[EventParticipant.Response.ACCEPTED,
                                                EventParticipant.Response.DECLINED,
                                                EventParticipant.Response.TENTATIVE])
    comment = serializers.CharField(max_length=500, allow_blank=True, required=False, default="")


class RemindersSerializer(serializers.Serializer):
    minutes = serializers.ListField(child=serializers.IntegerField(min_value=0), max_length=5)


class ConflictCheckSerializer(serializers.Serializer):
    entity_id = serializers.IntegerField()
    start = LocalDateTimeField()
    end = LocalDateTimeField()
    participants = serializers.ListField(child=serializers.IntegerField(), required=False, default=list)
    exclude_event_id = serializers.UUIDField(required=False, allow_null=True)
