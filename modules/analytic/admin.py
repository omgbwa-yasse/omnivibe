from django.contrib import admin

from .models import AnalyticLine, Axis, DistributionRule, Section

admin.site.register([Axis, Section, DistributionRule])


@admin.register(AnalyticLine)
class AnalyticLineAdmin(admin.ModelAdmin):
    list_display = ("date", "axis", "section", "amount", "account_code", "entry_number", "source")
    list_filter = ("axis", "source")
