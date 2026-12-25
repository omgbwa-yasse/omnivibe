from django.contrib import admin

from .models import Calendar, Event, EventCategory

admin.site.register([Calendar, Event, EventCategory])
