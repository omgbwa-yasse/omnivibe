"""Numbering moves to the core sequences (P01 / P02): counters are copied, then MailCounter goes."""
from django.db import migrations, models

NAMES = {"in": "correspondence.incoming", "out": "correspondence.outgoing"}


def forward(apps, schema_editor):
    MailCounter = apps.get_model("omni_correspondence", "MailCounter")
    SequenceCounter = apps.get_model("omni_core", "SequenceCounter")
    for c in MailCounter.objects.all():
        SequenceCounter.objects.update_or_create(entity_id=c.entity_id, name=NAMES[c.direction], period=str(c.year),
                                                 defaults={"last": c.last})


def backward(apps, schema_editor):
    MailCounter = apps.get_model("omni_correspondence", "MailCounter")
    SequenceCounter = apps.get_model("omni_core", "SequenceCounter")
    reverse = {v: k for k, v in NAMES.items()}
    for c in SequenceCounter.objects.filter(name__in=NAMES.values()).exclude(period=""):
        MailCounter.objects.update_or_create(entity_id=c.entity_id, direction=reverse[c.name], year=int(c.period[:4]),
                                             defaults={"last": c.last})


class Migration(migrations.Migration):
    dependencies = [("omni_correspondence", "0001_initial"), ("omni_core", "0003_settings_sequences")]
    operations = [
        migrations.RunPython(forward, backward),
        migrations.DeleteModel(name="MailCounter"),
        migrations.AlterField(model_name="mail", name="number",
                              field=models.CharField(editable=False, max_length=40, verbose_name="number")),
    ]
