from omni.sector import module_urls

from . import services as s
from .models import Assessment, Enrollment, SchoolClass

urlpatterns = module_urls("omni_school", "school", [
    (Enrollment, "bill-fees", lambda e, actor=None: len(s.bill_fees(e, actor=actor))),
    (Enrollment, "transfer", lambda e, actor=None, to_class_id=None: s.transfer(
        e, to_class=SchoolClass.objects.get(pk=to_class_id, entity=e.entity), actor=actor)),
    (Assessment, "grades", s.record_grades),
    (SchoolClass, "year-end", s.decide_year_end),
])
