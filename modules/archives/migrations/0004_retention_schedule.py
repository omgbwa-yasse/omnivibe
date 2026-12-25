"""Retention schedule kept apart from the filing plan: a heading links (optionally) to a rule of the schedule.

The periods typed on headings become rules of the schedule: one rule per (entity, years, final action),
shared by every heading that had them."""
import django.core.validators
import django.db.models.deletion
from django.db import migrations, models

ACTIONS = {"destroy": "Destruction", "keep": "Conservation définitive", "review": "Tri"}


def to_schedule(apps, schema_editor):
    FilingNode = apps.get_model("omni_archives", "FilingNode")
    RetentionRule = apps.get_model("omni_archives", "RetentionRule")
    Document = apps.get_model("omni_archives", "Document")
    rules = {}
    for node in FilingNode.objects.exclude(retention_years__isnull=True).exclude(final_action="").order_by("pk"):
        key = (node.entity_id, node.retention_years, node.final_action)
        if key not in rules:
            code = f"R{node.retention_years:02d}-{node.final_action[:3].upper()}"
            rules[key] = RetentionRule.objects.create(
                entity_id=node.entity_id, code=code, final_action=node.final_action,
                retention_years=node.retention_years,
                title=f"{node.retention_years} ans, puis {ACTIONS.get(node.final_action, node.final_action).lower()}")
        node.retention_rule = rules[key]
        node.save(update_fields=["retention_rule"])
    for doc in Document.objects.exclude(closed_at__isnull=True).select_related("node"):
        if doc.node.retention_rule_id:
            doc.retention_rule_id = doc.node.retention_rule_id
            doc.save(update_fields=["retention_rule"])


def to_headings(apps, schema_editor):
    FilingNode = apps.get_model("omni_archives", "FilingNode")
    for node in FilingNode.objects.exclude(retention_rule__isnull=True).select_related("retention_rule"):
        node.retention_years = node.retention_rule.retention_years
        node.final_action = node.retention_rule.final_action
        node.save(update_fields=["retention_years", "final_action"])


class Migration(migrations.Migration):
    dependencies = [
        ("omni_archives", "0003_alter_filingnode_code"),
        ("omni_core", "0007_collaboration"),
    ]

    operations = [
        migrations.CreateModel(
            name="RetentionRule",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("code", models.CharField(max_length=30, verbose_name="rule code")),
                ("title", models.CharField(max_length=200, verbose_name="title")),
                ("retention_years", models.PositiveIntegerField(
                    validators=[django.core.validators.MinValueValidator(0)], verbose_name="retention (years)")),
                ("final_action", models.CharField(choices=[("destroy", "Destroy"), ("keep", "Keep permanently"),
                                                           ("review", "Review")], max_length=10,
                                                  verbose_name="final action")),
                ("legal_reference", models.CharField(blank=True, max_length=255, verbose_name="legal reference",
                                                     help_text="Law, decree, article or internal rule that sets "
                                                               "this period.")),
                ("legal_text", models.TextField(blank=True, verbose_name="text cited",
                                                help_text="Extract of the legal text, or link to it.")),
                ("notes", models.TextField(blank=True, verbose_name="notes")),
                ("is_active", models.BooleanField(default=True, verbose_name="active")),
                ("entity", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="+",
                                             to="omni_core.entity")),
            ],
            options={"verbose_name": "retention rule", "verbose_name_plural": "retention schedule",
                     "ordering": ["code"]},
        ),
        migrations.AddConstraint(
            model_name="retentionrule",
            constraint=models.UniqueConstraint(fields=("entity", "code"), name="uniq_retention_code"),
        ),
        migrations.AddField(
            model_name="filingnode",
            name="retention_rule",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                                    related_name="nodes", to="omni_archives.retentionrule",
                                    verbose_name="retention rule"),
        ),
        migrations.AddField(
            model_name="document",
            name="retention_rule",
            field=models.ForeignKey(blank=True, editable=False, null=True,
                                    on_delete=django.db.models.deletion.PROTECT, related_name="documents",
                                    to="omni_archives.retentionrule", verbose_name="retention rule"),
        ),
        migrations.RunPython(to_schedule, to_headings),
        migrations.RemoveField(model_name="filingnode", name="retention_years"),
        migrations.RemoveField(model_name="filingnode", name="final_action"),
    ]
