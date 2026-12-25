# Mounted under /api/v1/ by omni/urls.py.
from django.urls import path, re_path

from . import api

U = r"[0-9a-f-]{36}"

urlpatterns = [
    path("collections/receivables", api.receivables),
    path("collections/run", api.run),
    path("collections/cases", api.cases),
    path("collections/cases/<uuid:pk>", api.case_detail),
    re_path(rf"^collections/cases/(?P<pk>{U})/(?P<action>promise|plan|dispute|legal|close|assign|email)$",
            api.case_action),
    path("collections/promises/<uuid:pk>/cancel", api.promise_cancel),
    path("collections/disputes/<uuid:pk>/resolve", api.dispute_resolve),
    path("collections/reminders", api.reminders),
    path("collections/reminders/send-all", api.reminders_send_all),
    re_path(rf"^collections/reminders/(?P<pk>{U})/(?P<action>send|cancel)$", api.reminder_action),
    path("collections/scenarios", api.scenarios),
    path("collections/scenarios/<uuid:pk>", api.scenario_detail),
    path("collections/scenarios/<uuid:pk>/steps", api.steps),
    path("collections/steps/<uuid:pk>", api.step_detail),
]
