from django.urls import path

from omni.sector import module_urls

from . import services as s
from .models import HtmlTemplate

urlpatterns = module_urls("omni_documents_html_pdf", "documents_html_pdf", [(HtmlTemplate, "preview", s.preview)]) + [
    path("documents_html_pdf/templates/<int:pk>/pdf", s.pdf_view, name="documents_html_pdf_pdf")]
