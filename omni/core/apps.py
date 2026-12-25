from django.apps import AppConfig


class CoreConfig(AppConfig):
    name = "omni.core"
    label = "omni_core"
    verbose_name = "Omni – noyau"

    def ready(self):
        from django.db.models.signals import post_save

        from .models import Entity
        post_save.connect(_forget_activation, sender=Entity, dispatch_uid="omni_activation_cache")

        # One PostgreSQL schema per application (omni.core.schemas).
        from django.db.backends.signals import connection_created
        from django.db.models.signals import post_migrate

        from . import schemas
        connection_created.connect(schemas.on_connection, dispatch_uid="omni_search_path")
        post_migrate.connect(schemas.on_migrate, dispatch_uid="omni_app_schemas")


def _forget_activation(sender, instance, **kwargs):
    from .activation import forget
    forget(instance.pk)
