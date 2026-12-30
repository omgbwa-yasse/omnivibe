"""Registers the « slides » kind on module 147 (modules/office/kinds.py)."""
from modules.office.kinds import Format, Kind, register

from . import deck, pdf, pptx_read, pptx_write

register(Kind(
    code="slides", label="Présentation PowerPoint", label_en="PowerPoint presentation", addon="office_slides",
    blank=deck.blank, to_text=deck.to_text, validate=deck.validate, from_markdown=deck.from_markdown,
    pdf=pdf.dump,
    formats=[
        Format("pptx", pptx_write.PPTX, load=pptx_read.load, dump=pptx_write.dump),
        Format("md", "text/markdown", dump=lambda content, ctx, title: deck.to_markdown(content).encode()),
    ]))
