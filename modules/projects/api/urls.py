from rest_framework.routers import SimpleRouter

from .views import MilestoneViewSet, ProjectViewSet

router = SimpleRouter(trailing_slash=False)
router.register("projects/projects", ProjectViewSet, basename="projects-projects")
router.register("projects/milestones", MilestoneViewSet, basename="projects-milestones")

urlpatterns = router.urls
