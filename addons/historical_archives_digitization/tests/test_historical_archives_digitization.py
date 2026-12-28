import io

import pytest
from PIL import Image as PILImage

from addons.historical_archives_digitization import services as s
from addons.historical_archives_digitization.models import Campaign, Image, Job
from modules.historical_archives.models import DigitalObject
from modules.historical_archives.tests.test_historical_archives import w  # noqa: F401
from omni.sector import RuleError


def png(dpi=400, mode="RGB", size=(1200, 1600)) -> bytes:
    out = io.BytesIO()
    PILImage.new(mode, size, "white").save(out, format="PNG", dpi=(dpi, dpi))
    return out.getvalue()


def _job(w, **kw):  # noqa: F811
    c = Campaign.objects.create(entity=w.a, name="Sauvegarde 1W", state="running")
    return Job.objects.create(entity=w.a, campaign=c, unit=w.fonds, **kw)


def test_capture_check_and_deposit(w):  # noqa: F811
    job = _job(w, pages_expected=2)
    imgs = s.add_images(job, [("p1.png", "image/png", png()), ("p2.png", "image/png", png(dpi=150, mode="L"))])
    assert imgs[0].issues == [] and len(imgs[1].issues) == 2
    with pytest.raises(RuleError):
        s.add_images(job, [("x.pdf", "application/pdf", b"%PDF")])
    s.scanned(job)
    out = s.approve(job, actor=w.manager)
    assert out["deposited"] == 2 and job.state == "deposited" and not Image.objects.exists()
    objs = DigitalObject.objects.filter(unit=w.fonds, origin="digitization")
    masters, access = objs.filter(role="master"), objs.filter(role="access")
    assert masters.count() == 2 and access.count() == 2
    assert {o.filename for o in masters} == {"1W_0001.png", "1W_0002.png"}
    assert all(a.derived_from_id in set(masters.values_list("pk", flat=True)) for a in access)


def test_count_checked_and_reject_back_to_capture(w):  # noqa: F811
    job = _job(w, pages_expected=3)
    s.add_images(job, [("p1.png", "image/png", png())])
    with pytest.raises(RuleError):
        s.scanned(job)
    job.pages_expected = 1
    job.save()
    s.scanned(job)
    with pytest.raises(RuleError):
        s.reject(job)
    s.reject(job, notes="Page floue")
    assert job.state == "rejected" and not job.images.exists()
    s.add_images(job, [("p1.png", "image/png", png())])


def test_closed_campaign_takes_no_job(w):  # noqa: F811
    c = Campaign.objects.create(entity=w.a, name="Close", state="closed")
    with pytest.raises(RuleError):
        Job.objects.create(entity=w.a, campaign=c, unit=w.fonds)
