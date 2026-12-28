import pytest

from addons.documents_html_pdf import services as s
from addons.documents_html_pdf.models import HtmlTemplate
from modules.documents import services as docs
from omni.sector import RuleError
from omni.testing import EntityFactory

pytestmark = pytest.mark.django_db


def _t(entity, **kw):
    return HtmlTemplate.objects.create(entity=entity, name="Facture", html=kw.pop("html", "<h1>{{ client }}</h1>"),
                                       **kw)


def test_fields_escaped_and_scripts_removed():
    t = _t(EntityFactory(), html='<p onclick="x()">{{ client }}</p><script>alert(1)</script><img src="http://x/y.png">')
    out = s.document(t, {"client": "<b>Alpha</b>"})
    assert "&lt;b&gt;Alpha&lt;/b&gt;" in out and "<script" not in out and "onclick" not in out
    assert 'src="#' in out


def test_one_active_template_per_code():
    e = EntityFactory()
    _t(e, code="invoice")
    with pytest.raises(RuleError):
        _t(e, code="invoice")


@pytest.mark.skipif(not s.browser(), reason="no Chrome/Edge")
def test_module_pdf_comes_from_html_template():
    e = EntityFactory()
    _t(e, code="html-test", html="<h1>Bonjour {{ client }}</h1><div class='page-break'></div><p>Page 2</p>",
       footer_html="<small>{{ entity.name }}</small>")
    pdf = docs.render_pdf(entity_id=e.pk, code="html-test", context={"client": "Alpha"})
    assert pdf.startswith(b"%PDF") and pdf.count(b"/Type /Page") - pdf.count(b"/Type /Pages") >= 2
