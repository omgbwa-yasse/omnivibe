from django.urls import path

from omni.sector import module_urls

from . import services as s
from .models import Template

urlpatterns = [path("products_variants/matrix", s.matrix_view)] + module_urls(
    "omni_products_variants", "products_variants", [(Template, "generate", s.generate)])
