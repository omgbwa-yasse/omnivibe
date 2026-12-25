from omni.apps import OmniModuleConfig


class ArchivesStorageWebdavConfig(OmniModuleConfig):
    default = True
    name = "addons.archives_storage_webdav"
    label = "omni_archives_storage_webdav"
    verbose_name = "WebDAV (Nextcloud, ownCloud…)"

    def ready(self):
        super().ready()
        from modules.archives.storage import register

        from .provider import WebDavProvider
        register(WebDavProvider)  # extension point `storage_providers` of module 14
