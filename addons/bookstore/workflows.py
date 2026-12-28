from omni.vertical import T, Workflow

from .models import SchoolList

M = "bookstore"
list_flow = Workflow(
    SchoolList,
    M,
    {
        "publish": T(("draft",), "published", "change_schoollist", "bookstore.list.published"),
        "archive": T(("published",), "archived", "change_schoollist"),
        "revise": T(("published",), "draft", "change_schoollist"),
    },
)
