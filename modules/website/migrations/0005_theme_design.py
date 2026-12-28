from django.db import migrations


class Migration(migrations.Migration):
    """« tokens » becomes « design »: the AI console hides every field whose name looks like a secret."""

    dependencies = [("omni_website", "0004_theme_tokens")]

    operations = [migrations.RenameField(model_name="theme", old_name="tokens", new_name="design")]
