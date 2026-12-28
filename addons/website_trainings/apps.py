from omni.apps import OmniModuleConfig


class WebsiteTrainingsConfig(OmniModuleConfig):
    default = True
    name = "addons.website_trainings"
    label = "omni_website_trainings"
    verbose_name = "Formations sur le site"

    def ready(self):
        super().ready()
        from . import blocks  # noqa: F401
