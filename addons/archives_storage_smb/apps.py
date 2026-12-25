from omni.apps import OmniModuleConfig


class ArchivesStorageSmbConfig(OmniModuleConfig):
    default = True
    name = "addons.archives_storage_smb"
    label = "omni_archives_storage_smb"
    verbose_name = "NAS / network share (SMB)"

    def ready(self):
        super().ready()
        from omni.storage import register

        from .provider import SmbProvider
        register(SmbProvider)  # storage spaces of the core and extension point `storage_providers` of module 14
