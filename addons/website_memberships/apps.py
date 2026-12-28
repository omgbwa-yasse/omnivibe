from omni.apps import OmniModuleConfig


class WebsiteMembershipsConfig(OmniModuleConfig):
    default = True
    name = "addons.website_memberships"
    label = "omni_website_memberships"
    verbose_name = "Adhésion en ligne"

    def ready(self):
        super().ready()
        from . import blocks  # noqa: F401
