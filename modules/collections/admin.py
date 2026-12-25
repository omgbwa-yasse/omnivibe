from django.contrib import admin

from .models import Case, Dispute, Promise, Reminder, Scenario, Step

admin.site.register([Case, Dispute, Promise, Reminder, Scenario, Step])
