from django.contrib import admin

from .models import Asset, Category, Count, DepreciationLine, Inventory, Revaluation

admin.site.register([Asset, Category, Count, DepreciationLine, Inventory, Revaluation])
