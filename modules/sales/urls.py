from omni.sector import module_urls

from . import services as s
from .models import SalesDocument

urlpatterns = module_urls("omni_sales", "sales", [
    (SalesDocument, "post", s.post_document),
    (SalesDocument, "accept", s.accept_quote),
    (SalesDocument, "pay", s.register_payment),
    (SalesDocument, "credit-note", s.credit_note),
    (SalesDocument, "cancel", s.cancel),
])
