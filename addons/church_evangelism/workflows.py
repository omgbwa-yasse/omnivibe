from omni.vertical import T, Workflow

from .models import Campaign, FieldContact, Outing

M = "church_evangelism"

campaign_flow = Workflow(Campaign, M, {
    "launch": T(("planned",), "running", "change_campaign"),
    "close": T(("running",), "closed", "change_campaign", "church_evangelism.campaign.closed"),
})
outing_flow = Workflow(Outing, M, {
    "done": T(("planned",), "done", "change_outing"),
    "cancel": T(("planned",), "cancelled", "change_outing"),
})
contact_flow = Workflow(FieldContact, M, {
    "followed": T(("new",), "followed", "change_fieldcontact"),
    "lost": T(("new", "followed"), "lost", "change_fieldcontact"),
})
