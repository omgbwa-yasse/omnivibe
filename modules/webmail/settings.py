"""Configuration checks of module 138 (docs/03-configuration.md §3.6)."""

import os

from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "webmail"


@configuration_check(module=M, code="C01", blocking=False, fix="/admin/settings",
                     label=_("Encryption key of the passwords"),
                     message=_("Set OMNI_SECRETS_KEY so the stored passwords do not depend on SECRET_KEY."))
def has_key(entity_id: int) -> bool:
    return bool(os.environ.get("OMNI_SECRETS_KEY"))
