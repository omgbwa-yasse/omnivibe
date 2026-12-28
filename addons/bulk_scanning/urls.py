from django.urls import path

from omni.sector import module_urls

from . import services as s
from .models import Batch

urlpatterns = [path("bulk_scanning/batches/<int:pk>/files", s.files_view, name="bulk_scanning_files"),
               path("bulk_scanning/separator", s.separator_view, name="bulk_scanning_separator")] + \
    module_urls("omni_bulk_scanning", "bulk_scanning", [(Batch, "close", s.close)])
