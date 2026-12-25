from omni.apps import OmniModuleConfig


class ArchivesStorageS3Config(OmniModuleConfig):
    default = True
    name = "addons.archives_storage_s3"
    label = "omni_archives_storage_s3"
    verbose_name = "Amazon S3 / S3-compatible storage"

    def ready(self):
        super().ready()
        from modules.archives.storage import register

        from .provider import S3Provider
        register(S3Provider)  # extension point `storage_providers` of module 14
