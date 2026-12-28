from django.urls import path

from omni.sector import module_urls

from . import services as s

urlpatterns = [path("products_images/gallery", s.gallery_view)] + module_urls("omni_products_images", "products_images", [])
