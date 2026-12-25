from omni.apps import OmniModuleConfig


class ArchivesConfig(OmniModuleConfig):
    default = True
    name = "modules.archives"
    label = "omni_archives"
    verbose_name = "Archives / DMS"

    def ready(self):
        super().ready()
        from omni.imports import register as register_import

        from .importer import IMPORTER, SCHEDULE_IMPORTER
        register_import(SCHEDULE_IMPORTER)
        register_import(IMPORTER)  # import assistant (module 123)
        from omni.search import register

        from .search import provider
        register("archives", provider)  # global search (module 122)
        from . import settings  # noqa: F401 — configuration checks C01–C03
