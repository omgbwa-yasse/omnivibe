from omni.vertical import T, Workflow

from . import services as s
from .models import Form, Submission

M = "forms"
form_flow = Workflow(
    Form,
    M,
    {
        "publish": T(("draft", "closed"), "published", "publish_form", "forms.form.published"),
        "close": T(("published",), "closed", "publish_form", "forms.form.closed"),
        "reopen": T(("closed",), "draft", "publish_form"),
    },
    guards={"publish": s.guard_publish},
    effects={"publish": s.effect_publish},
)
submission_flow = Workflow(
    Submission,
    M,
    {
        "start": T(("received",), "in_progress", "handle_submission"),
        "done": T(("received", "in_progress"), "done", "handle_submission"),
        "reject": T(("received", "in_progress"), "rejected", "handle_submission", reason=True),
        "spam": T(("received", "in_progress"), "spam", "handle_submission"),
        "restore": T(("spam", "rejected"), "received", "handle_submission"),
    },
    effects={"done": s.effect_done},
)
