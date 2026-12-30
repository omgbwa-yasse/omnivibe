"""Shows « Archiver » and what is already filed in the lists of module 147 (modules/office/services.py, EXTRAS)."""
from modules.office import services as office

from . import services as s

office.EXTRAS["archive"] = office.Extra(offered=s.offered, cards=s.cards)
