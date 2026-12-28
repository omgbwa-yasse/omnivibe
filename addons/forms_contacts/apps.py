from omni.apps import OmniModuleConfig


class FormsContactsConfig(OmniModuleConfig):
    default = True
    name = "addons.forms_contacts"
    label = "omni_forms_contacts"
    verbose_name = "Réponses vers Contacts"

    def ready(self):
        super().ready()
        from .handlers import register

        register()
