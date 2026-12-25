"""The declaration as an XML message, after the ASYCUDA World SAD (Single Administrative Document) layout.

The exact tags expected by a national installation of ASYCUDA World or by the GUCE are agreed with the customs
administration when the forwarder's access is opened; this layout carries every field they ask for."""
from __future__ import annotations

import xml.etree.ElementTree as ET

REGIMES = {"IM4": ("IM", "4"), "IM5": ("IM", "5"), "IM7": ("IM", "7"), "EX1": ("EX", "1"), "EX3": ("EX", "3"),
           "T1": ("TR", "8")}


def _sub(parent, tag: str, text=None):
    el = ET.SubElement(parent, tag)
    if text not in (None, ""):
        el.text = str(text)
    return el


def build(decl, *, office: str, declarant: str) -> str:
    s = decl.shipment
    kind, proc = REGIMES.get(decl.regime.upper(), (decl.regime[:2].upper(), decl.regime[2:] or "4"))
    root = ET.Element("ASYCUDA", {"version": "omni-0.1"})
    ident = _sub(root, "Identification")
    off = _sub(ident, "Office_segment")
    _sub(off, "Customs_clearance_office_code", office)
    typ = _sub(ident, "Type")
    _sub(typ, "Type_of_declaration", kind)
    _sub(typ, "General_procedure_code", proc)
    _sub(ident, "Manifest_reference_number", s.transport_document)
    _sub(ident, "Omni_file", s.number)
    traders = _sub(root, "Traders")
    _sub(_sub(traders, "Exporter"), "Exporter_name", s.shipper)
    _sub(_sub(traders, "Consignee"), "Consignee_name", s.consignee or str(s.customer))
    _sub(_sub(root, "Declarant"), "Declarant_code", declarant)
    gen = _sub(root, "General_information")
    _sub(gen, "Delivery_terms_code", s.incoterm)
    tr = _sub(root, "Transport")
    _sub(tr, "Mode_of_transport", s.mode)
    _sub(tr, "Identity_of_means_of_transport", s.carrier)
    _sub(tr, "Place_of_loading", s.origin)
    _sub(tr, "Location_of_goods", s.destination)
    total = 0
    for i, ln in enumerate(decl.lines.all().order_by("pk"), start=1):
        it = _sub(root, "Item")
        _sub(it, "Item_number", i)
        tar = _sub(it, "Tarification")
        _sub(_sub(tar, "HScode"), "Commodity_code", ln.hs_code)
        _sub(_sub(it, "Goods_description"), "Description_of_goods", ln.description)
        _sub(it, "Country_of_origin_code", ln.origin_country)
        _sub(_sub(it, "Valuation_item"), "Total_CIF_itm", f"{ln.customs_value:.2f}")
        total += ln.customs_value
    _sub(_sub(root, "Valuation"), "Total_CIF", f"{total:.2f}")
    ET.indent(root)
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode")
