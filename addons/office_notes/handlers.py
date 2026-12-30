"""Registers the « note » kind on module 147 (modules/office/kinds.py)."""
from modules.office import pdf
from modules.office import richtext as rt
from modules.office.kinds import Format, Kind, register


def _title(text: str, title: str) -> str:
    return text if text.lstrip().startswith("# ") else f"# {title}\n\n{text}"


register(Kind(
    code="note", label="Note", label_en="Note", addon="office_notes", blank=rt.blank, to_text=rt.to_text,
    validate=rt.validate, from_markdown=rt.from_markdown,
    pdf=lambda content, ctx, title, pages=None: pdf.dump(content, ctx, title, pages, heading=True),
    formats=[
        Format("md", "text/markdown", load=lambda data, ctx: rt.from_markdown(data.decode("utf-8-sig", "replace")),
               dump=lambda content, ctx, title: _title(rt.to_markdown(content), title).encode()),
        Format("txt", "text/plain", load=lambda data, ctx: rt.from_plain(data.decode("utf-8-sig", "replace")),
               dump=lambda content, ctx, title: (rt.to_text(content) + "\n").encode()),
    ]))
