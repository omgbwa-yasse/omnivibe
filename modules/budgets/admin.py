from django.contrib import admin

from .models import Budget, BudgetLine, Commitment, CreditTransfer

admin.site.register([Budget, BudgetLine, Commitment, CreditTransfer])
