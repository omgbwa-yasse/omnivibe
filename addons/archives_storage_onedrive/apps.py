from omni.apps import OmniModuleConfig


class ArchivesStorageOnedriveConfig(OmniModuleConfig):
    default = True
    name = "addons.archives_storage_onedrive"
    label = "omni_archives_storage_onedrive"
    verbose_name = "Microsoft OneDrive / SharePoint"

    def ready(self):
        super().ready()
        from modules.archives.storage import register

        from .provider import OneDriveProvider
        register(OneDriveProvider)  # extension point `storage_providers` of module 14
