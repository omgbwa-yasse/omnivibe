"""Versions move from a Django FileField to (provider, storage_ref); storage configs per entity."""
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def file_to_ref(apps, schema_editor):
    Version = apps.get_model("omni_archives", "DocumentVersion")
    for v in Version.objects.exclude(file=""):
        v.provider, v.storage_ref = "local", v.file.name
        v.save(update_fields=["provider", "storage_ref"])


def ref_to_file(apps, schema_editor):
    Version = apps.get_model("omni_archives", "DocumentVersion")
    for v in Version.objects.filter(provider="local").exclude(storage_ref=""):
        v.file = v.storage_ref
        v.save(update_fields=["file"])


class Migration(migrations.Migration):
    dependencies = [
        ("omni_archives", "0001_initial"),
        ("omni_core", "0002_auditlog_grant"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField("documentversion", "provider", models.CharField(default="local", max_length=30)),
        migrations.AddField("documentversion", "storage_ref", models.CharField(blank=True, max_length=500)),
        migrations.RunPython(file_to_ref, ref_to_file),
        migrations.RemoveField("documentversion", "file"),
        migrations.CreateModel(
            name="StorageConfig",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("provider", models.CharField(max_length=30, verbose_name="provider")),
                ("options", models.JSONField(blank=True, default=dict)),
                ("secrets_encrypted", models.TextField(blank=True)),
                ("is_active", models.BooleanField(default=False)),
                ("last_check_at", models.DateTimeField(blank=True, null=True)),
                ("last_check_ok", models.BooleanField(null=True)),
                ("last_error", models.CharField(blank=True, max_length=500)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("entity", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="+",
                                             to="omni_core.entity")),
                ("updated_by", models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT,
                                                 related_name="+", to=settings.AUTH_USER_MODEL)),
            ],
            options={"constraints": [
                models.UniqueConstraint(fields=("entity", "provider"), name="uniq_storage_provider"),
                models.UniqueConstraint(condition=models.Q(("is_active", True)), fields=("entity",),
                                        name="one_active_storage"),
            ]},
        ),
    ]
