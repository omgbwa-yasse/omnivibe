from omni.apps import OmniModuleConfig


class SchoolParentPortalConfig(OmniModuleConfig):
    default = True
    name = "addons.school_parent_portal"
    label = "omni_school_parent_portal"
    verbose_name = "School parent portal"

    def ready(self):
        super().ready()
        from addons.portal import services as portal

        from .services import section
        if section not in portal.SECTIONS:
            portal.SECTIONS.append(section)
        portal.HIDDEN_KINDS.add("omni_school.student")
