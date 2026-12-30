"""Registers the « sheet » kind on module 147 (modules/office/kinds.py)."""
from modules.office.kinds import Format, Kind, register

from . import book, pdf, xlsx_read, xlsx_write

register(Kind(
    code="sheet", label="Feuille de calcul Excel", label_en="Excel spreadsheet", addon="office_sheets",
    blank=book.blank, to_text=book.to_text, validate=book.validate, from_markdown=book.from_markdown,
    pdf=pdf.dump,
    formats=[
        Format("xlsx", xlsx_write.XLSX, load=xlsx_read.load, dump=xlsx_write.dump),
        Format("csv", "text/csv", load=xlsx_read.load_csv, dump=xlsx_write.dump_csv),
    ]))
