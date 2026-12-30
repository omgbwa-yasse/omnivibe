"""Registers the « word » kind on module 147 (modules/office/kinds.py)."""
from modules.office import pdf
from modules.office import richtext as rt
from modules.office.kinds import Format, Kind, register

from . import docx_read, docx_write

DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

register(Kind(
    code="word", label="Document Word", label_en="Word document", addon="office_word", blank=rt.blank,
    to_text=rt.to_text, validate=rt.validate, from_markdown=rt.from_markdown, pdf=pdf.dump,
    formats=[
        Format("docx", DOCX, load=docx_read.load, dump=docx_write.dump),
        Format("md", "text/markdown", dump=lambda content, ctx, title: rt.to_markdown(content).encode()),
        Format("txt", "text/plain", load=lambda data, ctx: rt.from_plain(data.decode("utf-8-sig", "replace")),
               dump=lambda content, ctx, title: (rt.to_text(content) + "\n").encode()),
    ]))
