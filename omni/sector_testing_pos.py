"""POS session helper for business module tests."""
from modules.pos import services as pos
from modules.pos.models import PosRegister


def open_till(w, opening_cash=0):
    return pos.open_session(PosRegister.objects.create(entity=w.entity, name="Caisse"), opening_cash=opening_cash)
