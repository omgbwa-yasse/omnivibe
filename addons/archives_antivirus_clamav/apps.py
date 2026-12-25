import os

from omni.apps import OmniModuleConfig


class ArchivesAntivirusClamavConfig(OmniModuleConfig):
    default = True
    name = "addons.archives_antivirus_clamav"
    label = "omni_archives_antivirus_clamav"
    verbose_name = "ClamAV antivirus"

    def ready(self):
        super().ready()
        # Scanning starts only once a clamd address is configured: installing the add-on alone
        # must not block every upload of a server that has no ClamAV yet.
        if os.environ.get("OMNI_CLAMAV_HOST"):
            from modules.archives.files import register_scanner

            from .scanner import SCANNER
            register_scanner(SCANNER)  # extension point `file_scanners` of module 14
