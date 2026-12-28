from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("omni_website", "0003_site_analytics_site_id_site_analytics_url")]

    operations = [
        migrations.AddField(
            model_name="theme",
            name="tokens",
            field=models.JSONField(blank=True, default=dict, verbose_name="design tokens"),
        ),
    ]
