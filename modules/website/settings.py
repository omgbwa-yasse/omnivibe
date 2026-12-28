"""Configuration checks of module 130."""

from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "website"


@configuration_check(
    module=M,
    code="C01",
    blocking=True,
    fix="/apps/website/sites",
    label=_("Site"),
    message=_("Create a site (name, public address) and its starter pages."),
)
def has_site(entity_id: int) -> bool:
    from .models import Site

    return Site.objects.filter(entity_id=entity_id, archived_at__isnull=True).exists()


@configuration_check(
    module=M,
    code="C02",
    blocking=False,
    fix="/apps/website/pages",
    label=_("Home page"),
    message=_("Publish the home page of each site (page with an empty address)."),
)
def has_home(entity_id: int) -> bool:
    from .models import Site

    return not Site.objects.filter(entity_id=entity_id, archived_at__isnull=True, home_page__isnull=True).exists()
