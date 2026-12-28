"""The domains of values move to the core (omni_core.ValueDomain / DomainValue): rows copied with their ids,
the metadata fields and types point to the core table, then the archives tables are dropped."""
from django.db import migrations, models
from django.db.models.deletion import PROTECT, SET_NULL


def copy(apps, schema_editor):
    OldD, OldV = apps.get_model("omni_archives", "ValueDomain"), apps.get_model("omni_archives", "DomainValue")
    NewD, NewV = apps.get_model("omni_core", "ValueDomain"), apps.get_model("omni_core", "DomainValue")
    NewD.objects.bulk_create([NewD(id=d.id, entity_id=d.entity_id, module="archives", code=d.code, name=d.name,
                                   description=d.description, is_system=d.is_system, is_active=d.is_active)
                              for d in OldD.objects.all()])
    NewV.objects.bulk_create([NewV(id=v.id, domain_id=v.domain_id, code=v.code, label=v.label,
                                   description=v.description, order=v.order, is_active=v.is_active)
                              for v in OldV.objects.all()])
    from django.core.management.color import no_style
    sql = schema_editor.connection.ops.sequence_reset_sql(no_style(), [NewD, NewV])   # ids copied: realign
    with schema_editor.connection.cursor() as c:
        for line in sql:
            c.execute(line)


def copy_back(apps, schema_editor):
    """Undo: the archives tables were just recreated; refill them before the foreign keys point back to them."""
    OldD, OldV = apps.get_model("omni_archives", "ValueDomain"), apps.get_model("omni_archives", "DomainValue")
    NewD, NewV = apps.get_model("omni_core", "ValueDomain"), apps.get_model("omni_core", "DomainValue")
    OldD.objects.bulk_create([OldD(id=d.id, entity_id=d.entity_id, code=d.code, name=d.name,
                                   description=d.description, is_system=d.is_system, is_active=d.is_active)
                              for d in NewD.objects.filter(module="archives")])
    OldV.objects.bulk_create([OldV(id=v.id, domain_id=v.domain_id, code=v.code, label=v.label,
                                   description=v.description, order=v.order, is_active=v.is_active)
                              for v in NewV.objects.filter(domain__module="archives")])


class Migration(migrations.Migration):
    dependencies = [("omni_archives", "0007_producer"), ("omni_core", "0011_value_domains")]

    operations = [
        migrations.RunPython(copy, migrations.RunPython.noop),
        migrations.AlterField("metadatafield", "domain", models.ForeignKey(
            null=True, blank=True, on_delete=PROTECT, related_name="fields", to="omni_core.valuedomain",
            verbose_name="domain of values")),
        migrations.AlterField("recordtype", "domain", models.ForeignKey(
            null=True, blank=True, on_delete=SET_NULL, related_name="types", to="omni_core.valuedomain",
            verbose_name="domain of values")),
        migrations.RunPython(migrations.RunPython.noop, copy_back),   # reversed after the tables are recreated
        migrations.DeleteModel("DomainValue"),
        migrations.DeleteModel("ValueDomain"),
    ]
