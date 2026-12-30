from importlib import import_module, util

from django.apps import apps
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from omni import record_links, api, marketplace, statistics, vertical
from omni.apps import OmniModuleConfig
from omni.core import auth_api as core_api
from omni.core import config_api
from omni.core.models import Unit
from omni.resource import Resource

units = Resource(
    model=Unit, endpoint="units", fields=["id", "entity_id", "parent_id", "name"],
    writable=["name", "parent_id"], filters={"id", "name", "entity_id", "parent_id"},
    ordering="name", deletable=False,
)

from omni import collab  # noqa: E402

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/auth/login", core_api.login),
    path("api/v1/auth/logout", core_api.logout),
    path("api/v1/auth/me", core_api.me),
    path("api/v1/auth/login/2fa", core_api.login_two_factor),
    path("api/v1/auth/2fa", core_api.two_factor_status),
    path("api/v1/auth/2fa/setup", core_api.two_factor_setup),
    path("api/v1/auth/2fa/confirm", core_api.two_factor_confirm),
    path("api/v1/auth/2fa/disable", core_api.two_factor_disable),
    path("api/v1/auth/2fa/recovery", core_api.two_factor_recovery),
    path("api/v1/auth/security-policy", core_api.security_policy),
    path("api/v1/schema", SpectacularAPIView.as_view(), name="schema"),
    path("api/v1/docs", SpectacularSwaggerView.as_view(url_name="schema")),
    path("api/v1/modules", api.modules),
    path("api/v1/record-links", record_links.links_view),
    path("api/v1/entities", api.entities),
    path("api/v1/entities/<int:pk>", api.entity_detail),
    path("api/v1/config/icon-style", config_api.icon_style_view),
    path("api/v1/config/home-view", config_api.home_view_view),
    path("api/v1/config/export", config_api.export_view),
    path("api/v1/config/import", config_api.import_view),
    path("api/v1/config/<slug:module>/settings", config_api.settings_view),
    path("api/v1/config/<slug:module>/status", config_api.status_view),
    path("api/v1/config/<slug:module>/sequences", config_api.sequences_view),
    path("api/v1/vertical/modules", vertical.modules_view),
    path("api/v1/marketplace", marketplace.catalogue_view),
    path("api/v1/marketplace/<slug:module>", marketplace.detail_view),
    path("api/v1/marketplace/<slug:module>/<slug:action>", marketplace.action_view),
    path("api/v1/statistics/<slug:module>/_schema", statistics.schema_view),
    path("api/v1/statistics/<slug:module>/<slug:slug>", statistics.statistics_view),
    path("api/v1/vertical/<slug:module>/schema", vertical.schema_view),
    path("api/v1/", include(units.urls())),
    path("api/v1/me/activities", collab.my_activities),
    path("api/v1/me/colleagues", collab.colleagues),
    path("api/v1/", include("omni.storage.api")),
    path("api/v1/", include("omni.value_domains")),
]

# Each loaded module may expose `urls.py`; it is mounted under /api/v1/ automatically,
# so a module disabled with OMNI_ENABLED_MODULES has no endpoints at all.
for app in apps.get_app_configs():
    if isinstance(app, OmniModuleConfig) and util.find_spec(f"{app.name}.urls"):
        urlpatterns.append(path("api/v1/", include(import_module(f"{app.name}.urls"))))
