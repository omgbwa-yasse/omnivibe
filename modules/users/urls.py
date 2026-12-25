# Mounted under /api/v1/ by omni/urls.py.
from django.urls import path, re_path

from . import api

urlpatterns = [
    path("users", api.users),
    path("users/<int:pk>", api.user_detail),
    re_path(r"^users/(?P<pk>\d+)/(?P<action>deactivate|reactivate|password)$", api.user_action),
    path("permissions", api.catalog),
    path("grants", api.grants),
    path("grants/<int:pk>", api.grant_detail),
    path("access-profiles", api.profiles),
    path("access-profiles/<int:pk>", api.profile_detail),
    path("profile-assignments", api.profile_assignments),
    path("profile-assignments/<int:pk>", api.profile_assignment_detail),
]
