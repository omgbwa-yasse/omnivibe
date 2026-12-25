"""3.2 — the delivered event categories, for every existing entity (new ones get them on creation)."""
from django.db import migrations

CATEGORIES = [
    ("meeting", "Réunion", "Meeting", "#2563eb", False),
    ("appointment", "Rendez-vous", "Appointment", "#0891b2", False),
    ("travel", "Déplacement / mission", "Travel / mission", "#7c3aed", True),
    ("training", "Formation", "Training", "#16a34a", False),
    ("absence", "Absence / congé", "Absence / leave", "#dc2626", True),
    ("ceremony", "Cérémonie officielle", "Official ceremony", "#d97706", False),
]


def forward(apps, schema_editor):
    Entity = apps.get_model("omni_core", "Entity")
    EventCategory = apps.get_model("omni_calendar", "EventCategory")
    for entity in Entity.objects.all():
        for order, (code, fr, en, color, busy) in enumerate(CATEGORIES):
            EventCategory.objects.get_or_create(entity=entity, code=code, defaults={
                "labels": {"fr": fr, "en": en}, "color": color, "counts_as_busy": busy, "order": order})


def backward(apps, schema_editor):
    EventCategory = apps.get_model("omni_calendar", "EventCategory")
    EventCategory.objects.filter(code__in=[c[0] for c in CATEGORIES], events__isnull=True).delete()


class Migration(migrations.Migration):
    dependencies = [("omni_calendar", "0001_initial")]
    operations = [migrations.RunPython(forward, backward)]
