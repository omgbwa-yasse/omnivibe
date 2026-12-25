# Mounted under /api/v1/ by omni/urls.py.
from django.urls import path

from . import api

urlpatterns = [
    path("audit/logs", api.logs),
    path("audit/logs.csv", api.logs_csv),
    path("audit/logins", api.logins),
]
