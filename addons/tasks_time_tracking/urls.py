from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.sector import module_urls

from . import services as s
from .models import Entry

urlpatterns = [path("tasks_time_tracking/start", csrf_exempt(s.start_view)),
               path("tasks_time_tracking/summary", s.summary_view)] + module_urls(
    "omni_tasks_time_tracking", "tasks_time_tracking", [(Entry, "stop", s.stop)])
