"""RG07 — edition Cloud: a suspended organisation is read only (except billing and sign-in)."""
from __future__ import annotations

from django.conf import settings
from django.utils.translation import gettext_lazy as _

SAFE = {"GET", "HEAD", "OPTIONS"}
ALLOWED = ("/api/v1/auth/", "/api/v1/billing/")


class ReadOnlyWhenSuspended:
    message = _("Your subscription is suspended: Omni is read only until the overdue invoice is paid.")
    code = "subscription_suspended"

    def has_permission(self, request, view) -> bool:
        if getattr(settings, "OMNI_EDITION", "community") != "cloud" or request.method in SAFE:
            return True
        if request.path.startswith(ALLOWED):
            return True
        from .services import is_read_only
        return not is_read_only(request.user)

    def has_object_permission(self, request, view, obj) -> bool:
        return True
