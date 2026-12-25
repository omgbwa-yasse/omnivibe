# Mounted under /api/v1/ by omni/urls.py.
from django.urls import path

from .api import search

urlpatterns = [path("search", search)]
