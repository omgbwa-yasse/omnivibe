from django.contrib import admin

from .models import BudgetEntry, Milestone, Project, ProjectMember, ProjectTask

admin.site.register([Project, ProjectMember, Milestone, ProjectTask, BudgetEntry])
