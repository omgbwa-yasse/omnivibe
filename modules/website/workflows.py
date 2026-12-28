from omni.vertical import T, Workflow

from . import services as s
from .models import Page, Post, Site

M = "website"
site_flow = Workflow(
    Site,
    M,
    {
        "go_online": T(("draft", "offline"), "online", "publish_site", "website.site.online"),
        "go_offline": T(("online",), "offline", "publish_site", "website.site.offline", reason=True),
    },
    guards={"go_online": s.guard_online},
    effects={"go_online": s.effect_online},
)
page_flow = Workflow(
    Page,
    M,
    {
        "publish": T(
            ("draft", "published", "scheduled", "archived"), "published", "publish_page", "website.page.published"
        ),
        "schedule": T(("draft", "published", "archived"), "scheduled", "publish_page"),
        "unpublish": T(("published", "scheduled"), "archived", "publish_page", "website.page.unpublished"),
    },
    guards={"publish": s.guard_publish, "schedule": s.guard_schedule},
    effects={"publish": s.effect_publish},
)
post_flow = Workflow(
    Post,
    M,
    {
        "publish": T(("draft", "archived"), "published", "publish_post", "website.post.published"),
        "unpublish": T(("published",), "archived", "publish_post"),
    },
    effects={"publish": s.effect_post_publish},
)
