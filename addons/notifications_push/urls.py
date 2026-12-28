from django.urls import path

from . import services as s

urlpatterns = [path("notifications_push/key", s.key_view, name="notifications_push_key"),
               path("notifications_push/subscription", s.subscribe_view, name="notifications_push_subscription"),
               path("notifications_push/test", s.test_view, name="notifications_push_test")]
