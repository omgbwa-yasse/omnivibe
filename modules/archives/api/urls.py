from django.urls import path
from rest_framework.routers import SimpleRouter

from . import metadata as md
from .views import DocumentViewSet, FilingNodeViewSet, RetentionRuleViewSet, StorageViewSet

router = SimpleRouter(trailing_slash=False)
router.register("archives/retention-rules", RetentionRuleViewSet, basename="retention-rule")
router.register("archives/plan", FilingNodeViewSet, basename="filing-node")
router.register("archives/documents", DocumentViewSet, basename="document")
router.register("archives/storage", StorageViewSet, basename="archives-storage")

urlpatterns = [
    path("archives/metadata/domains", md.domains),
    path("archives/metadata/domains/<int:pk>", md.domain_detail),
    path("archives/metadata/fields", md.fields),
    path("archives/metadata/fields/<int:pk>", md.field_detail),
    path("archives/metadata/types", md.types),
    path("archives/metadata/types/<int:pk>", md.type_detail),
    path("archives/metadata/types/<int:pk>/form", md.form),
    path("archives/producers", md.producers),
    path("archives/folders", md.folders),
    path("archives/folders/<uuid:pk>", md.folder_detail),
    path("archives/documents/<uuid:pk>/describe", md.describe),
    *router.urls,
]
