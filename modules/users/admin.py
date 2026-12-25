from django.contrib import admin

from omni.core.models import Grant

if not admin.site.is_registered(Grant):
    admin.site.register(Grant)
