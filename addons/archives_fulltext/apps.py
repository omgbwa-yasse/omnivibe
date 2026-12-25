from omni.apps import OmniModuleConfig


class ArchivesFulltextConfig(OmniModuleConfig):
    default = True
    name = "addons.archives_fulltext"
    label = "omni_archives_fulltext"
    verbose_name = "Full-text search inside archived files"

    def ready(self):
        super().ready()
        from omni.events import bus
        from omni.search import register

        from . import services as s

        bus.subscribe("document.filed", s.on_version)
        bus.subscribe("document.versioned", s.on_version)
        bus.subscribe("document.destroyed", s.on_destroyed)
        register("archives_fulltext", s.provider)
