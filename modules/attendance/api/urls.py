from django.urls import path
from rest_framework.routers import SimpleRouter

from . import views

router = SimpleRouter(trailing_slash=False)
router.register("attendance/employees", views.EmployeeTimeViewSet, basename="attendance-employee")
router.register("attendance/punches", views.PunchViewSet, basename="attendance-punch")
router.register("attendance/anomalies", views.AnomalyViewSet, basename="attendance-anomaly")
router.register("attendance/requests", views.LeaveRequestViewSet, basename="attendance-request")
router.register("attendance/overtime", views.OvertimeViewSet, basename="attendance-overtime")
router.register("attendance/adjustments", views.AdjustmentViewSet, basename="attendance-adjustment")
router.register("attendance/periods", views.PeriodViewSet, basename="attendance-period")
router.register("attendance/timesheets", views.TimesheetViewSet, basename="attendance-timesheet")
router.register("attendance/schedules", views.ScheduleViewSet, basename="attendance-schedule")
router.register("attendance/holidays", views.HolidayViewSet, basename="attendance-holiday")
for prefix, model_cls in views.REFERENCES.items():
    router.register(f"attendance/{prefix}", views._reference_viewset(model_cls), basename=f"attendance-{prefix}")

urlpatterns = [
    path("attendance/me", views.me, name="attendance-me"),
    path("attendance/me/punch", views.me_punch, name="attendance-me-punch"),
    path("attendance/collective", views.collective, name="attendance-collective"),
    path("attendance/delegations", views.delegations, name="attendance-delegations"),
    path("attendance/team", views.team, name="attendance-team"),
    path("attendance/reports/<str:name>", views.report, name="attendance-report"),
    path("attendance/sheet", views.sheet, name="attendance-sheet"),
    path("attendance/export", views.export, name="attendance-export"),
    path("attendance/import/<str:kind>", views.import_file, name="attendance-import"),
    path("attendance/config/defaults", views.install_defaults, name="attendance-config-defaults"),
]

urlpatterns += router.urls
