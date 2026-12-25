"""MARC helpers: access points by format, MARCXML (MARC 21 slim, also used by Koha and PMB exports for
UNIMARC) read and write. ISO 2709 files are converted to MARCXML beforehand (yaz-marcdump, MarcEdit)."""
from __future__ import annotations

import xml.etree.ElementTree as ET

NS = "http://www.loc.gov/MARC21/slim"

# tag, subfields per access point and format (MARC 21 / UNIMARC)
MAP = {
    "marc21": {"title": ("245", "ab"), "author": ("100", "a"), "author2": ("110", "a"), "isbn": ("020", "a"),
               "publisher": ("264", "b"), "publisher2": ("260", "b"), "year": ("264", "c"), "year2": ("260", "c"),
               "subjects": ("650", "a"), "language": ("041", "a")},
    "unimarc": {"title": ("200", "ae"), "author": ("700", "ab"), "author2": ("710", "a"), "isbn": ("010", "a"),
                "publisher": ("214", "c"), "publisher2": ("210", "c"), "year": ("214", "d"), "year2": ("210", "d"),
                "subjects": ("606", "a"), "language": ("101", "a")},
}


def values(marc: dict, tag: str, codes: str) -> list[str]:
    out = []
    for f in marc.get("fields", []):
        if f.get("tag") == tag:
            parts = [v for c, v in f.get("subfields", []) if c in codes]
            if parts:
                out.append(" ".join(p.strip(" /:;,.") for p in parts))
    return out


def control(marc: dict, tag: str) -> str:
    return next((f.get("value", "") for f in marc.get("fields", []) if f.get("tag") == tag), "")


def access_points(fmt: str, marc: dict) -> dict:
    m = MAP[fmt]

    def first(key):
        return (values(marc, *m[key]) or values(marc, *m.get(key + "2", ("", ""))) or [""])[0]
    return {"title": first("title")[:500], "author": first("author")[:255],
            "isbn": first("isbn").replace("-", "").split(" ")[0][:20], "publisher": first("publisher")[:255],
            "year": "".join(ch for ch in first("year") if ch.isdigit())[:4],
            "subjects": " ; ".join(values(marc, *m["subjects"]))[:1000], "language": first("language")[:3]}


def parse_marcxml(text: str | bytes) -> list[dict]:
    root = ET.fromstring(text)
    recs = root.iter(f"{{{NS}}}record") if root.tag.startswith("{") else root.iter("record")
    out = []
    for r in recs:
        def q(n):
            return f"{{{NS}}}{n}" if r.tag.startswith("{") else n
        rec = {"leader": (r.findtext(q("leader")) or ""), "fields": []}
        for c in r.findall(q("controlfield")):
            rec["fields"].append({"tag": c.get("tag"), "value": c.text or ""})
        for d in r.findall(q("datafield")):
            rec["fields"].append({"tag": d.get("tag"), "ind1": d.get("ind1", " "), "ind2": d.get("ind2", " "),
                                  "subfields": [[s.get("code"), s.text or ""] for s in d.findall(q("subfield"))]})
        out.append(rec)
    return out


def to_marcxml(records: list[dict]) -> str:
    ET.register_namespace("", NS)
    col = ET.Element(f"{{{NS}}}collection")
    for rec in records:
        r = ET.SubElement(col, f"{{{NS}}}record")
        ET.SubElement(r, f"{{{NS}}}leader").text = rec.get("leader", "")
        for f in rec.get("fields", []):
            if "value" in f:
                ET.SubElement(r, f"{{{NS}}}controlfield", tag=f["tag"]).text = f["value"]
            else:
                d = ET.SubElement(r, f"{{{NS}}}datafield", tag=f["tag"], ind1=f.get("ind1", " "),
                                  ind2=f.get("ind2", " "))
                for code, val in f.get("subfields", []):
                    ET.SubElement(d, f"{{{NS}}}subfield", code=code).text = val
    return ET.tostring(col, encoding="unicode")


# Koha / PMB holdings: MARC 21 Koha uses 952 ($p barcode, $o call number, $y type, $a branch);
# UNIMARC (Koha and PMB) uses 995 ($f barcode, $k call number, $r type, $b branch).
HOLDINGS = {"marc21": ("952", "p", "o", "y", "a"), "unimarc": ("995", "f", "k", "r", "b")}
