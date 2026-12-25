from django.urls import path
from rest_framework.routers import SimpleRouter

from . import views

router = SimpleRouter(trailing_slash=False)
router.register("dashboards/boards", views.DashboardViewSet, basename="dashboards-board")
router.register("dashboards/widgets", views.WidgetViewSet, basename="dashboards-widget")
router.register("dashboards/alerts", views.AlertViewSet, basename="dashboards-alert")

urlpatterns = [
    path("dashboards/indicators", views.IndicatorsView.as_view(), name="dashboards-indicators"),
    path("dashboards/indicators/<str:code>", views.IndicatorValueView.as_view(), name="dashboards-indicator"),
    path("dashboards/home", views.HomeView.as_view(), name="dashboards-home"),
    path("dashboards/reports/usage", views.UsageView.as_view(), name="dashboards-usage"),
    *router.urls,
]
