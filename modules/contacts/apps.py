from omni.apps import OmniModuleConfig


class ContactsConfig(OmniModuleConfig):
    default = True
    name = "modules.contacts"
    label = "omni_contacts"
    verbose_name = "Contacts / CRM"

    def ready(self):
        super().ready()
        from omni.imports import register as register_import

        from .importer import IMPORTER
        register_import(IMPORTER)  # import assistant (module 123)
        from omni.search import register

        from .search import provider
        register("contacts", provider)  # global search (module 122)
