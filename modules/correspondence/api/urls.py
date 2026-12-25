from rest_framework.routers import SimpleRouter

from omni import collab
from omni.api import _auth

from .. import selectors
from .views import MailViewSet

router = SimpleRouter(trailing_slash=False)
router.register("correspondence/mails", MailViewSet, basename="mail")

# Core collaboration on a mail: digital attachments (scan, e-mail, file), thread, activities, followers.
collab.ENDPOINTS["omni_correspondence.mail"] = "correspondence/mails"
urlpatterns = collab.urls("correspondence/mails", lambda request: selectors.visible_mails(request.user),
                          _auth) + router.urls
