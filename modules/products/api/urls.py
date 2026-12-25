from rest_framework.routers import SimpleRouter

from .views import CategoryViewSet, ProductViewSet, UnitViewSet

router = SimpleRouter(trailing_slash=False)
router.register("products/items", ProductViewSet, basename="products-items")
router.register("products/units", UnitViewSet, basename="products-units")
router.register("products/categories", CategoryViewSet, basename="products-categories")

urlpatterns = router.urls
