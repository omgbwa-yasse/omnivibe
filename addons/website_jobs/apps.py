from omni.apps import OmniModuleConfig


class WebsiteJobsConfig(OmniModuleConfig):
    default = True
    name = "addons.website_jobs"
    label = "omni_website_jobs"
    verbose_name = "Offres d'emploi sur le site"

    def ready(self):
        super().ready()
        from . import blocks  # noqa: F401
