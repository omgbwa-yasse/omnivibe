from rest_framework.routers import SimpleRouter

from .views import CalendarViewSet, EventViewSet, ReminderViewSet, ReportViewSet

router = SimpleRouter(trailing_slash=False)
router.register("calendar/calendars", CalendarViewSet, basename="calendar-calendars")
router.register("calendar/events", EventViewSet, basename="calendar-events")
router.register("calendar/reminders", ReminderViewSet, basename="calendar-reminders")
router.register("calendar/reports", ReportViewSet, basename="calendar-reports")

urlpatterns = router.urls
