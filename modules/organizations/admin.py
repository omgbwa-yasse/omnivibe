from django.contrib import admin

from omni.core.models import Assignment, Entity, Organisation, Position, Unit

for model in (Organisation, Entity, Unit, Position, Assignment):
    if not admin.site.is_registered(model):
        admin.site.register(model)
