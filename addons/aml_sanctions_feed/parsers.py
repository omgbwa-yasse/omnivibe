"""Streaming readers of the official XML files. Each yields dicts {reference, name, aliases, birth_date, country}.

- UN: Security Council consolidated list (CONSOLIDATED_LIST / INDIVIDUAL, ENTITY).
- EU: Financial Sanctions Files, format 1.1 (export / sanctionEntity / nameAlias@wholeName).
- OFAC: SDN.XML (sdnList / sdnEntry, akaList).
XML entities are refused: the files never use them (protection against entity expansion).
"""
from __future__ import annotations

import datetime as dt
import io
import re
import xml.etree.ElementTree as ET
from collections.abc import Iterator


class ParseError(Exception):
    pass


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _iter(data: bytes, wanted: set[str]) -> Iterator[ET.Element]:
    if b"<!ENTITY" in data[:20000]:
        raise ParseError("Fichier refusé : il déclare des entités XML.")
    try:
        for _, el in ET.iterparse(io.BytesIO(data), events=("end",)):
            if _local(el.tag) in wanted:
                yield el
                el.clear()
    except ET.ParseError as e:
        raise ParseError(f"XML illisible : {e}") from None


def _date(text: str | None) -> dt.date | None:
    text = (text or "").strip()
    for fmt in ("%Y-%m-%d", "%d %b %Y", "%Y"):
        try:
            d = dt.datetime.strptime(text[:11] if fmt != "%Y" else text[:4], fmt).date()
            return d if fmt != "%Y" else None    # a year alone is not a birth date
        except ValueError:
            continue
    return None


def _clean(name: str) -> str:
    return re.sub(r"\s+", " ", name or "").strip()[:255]


def _children(el: ET.Element, name: str) -> list[ET.Element]:
    return [c for c in el.iter() if _local(c.tag) == name]


def _text(el: ET.Element, name: str) -> str:
    for c in el:
        if _local(c.tag) == name:
            return (c.text or "").strip()
    return ""


def un(data: bytes) -> Iterator[dict]:
    for el in _iter(data, {"INDIVIDUAL", "ENTITY"}):
        parts = [_text(el, k) for k in ("FIRST_NAME", "SECOND_NAME", "THIRD_NAME", "FOURTH_NAME")]
        name = _clean(" ".join(p for p in parts if p))
        if not name:
            continue
        aliases = [_clean(a.text or "") for a in _children(el, "ALIAS_NAME") if (a.text or "").strip()]
        dob = next((_date(d.text) for d in _children(el, "DATE") if _date(d.text)), None)
        nat = next((_text(n, "VALUE") for n in _children(el, "NATIONALITY") if _text(n, "VALUE")), "")
        yield {"reference": _text(el, "REFERENCE_NUMBER") or _text(el, "DATAID"), "name": name,
               "aliases": aliases[:20], "birth_date": dob, "country": "", "note": nat}


def eu(data: bytes) -> Iterator[dict]:
    for el in _iter(data, {"sanctionEntity"}):
        names = [_clean(n.get("wholeName", "")) for n in _children(el, "nameAlias") if n.get("wholeName")]
        if not names:
            continue
        dob = next((_date(b.get("birthdate")) for b in _children(el, "birthdate") if _date(b.get("birthdate"))), None)
        country = next((c.get("countryIso2Code", "") for c in _children(el, "citizenship")
                        if len(c.get("countryIso2Code", "")) == 2), "")
        yield {"reference": el.get("euReferenceNumber") or el.get("logicalId", ""), "name": names[0],
               "aliases": list(dict.fromkeys(names[1:]))[:20], "birth_date": dob, "country": country.upper()}


def ofac(data: bytes) -> Iterator[dict]:
    for el in _iter(data, {"sdnEntry"}):
        name = _clean(f"{_text(el, 'firstName')} {_text(el, 'lastName')}")
        if not name:
            continue
        aliases = []
        for aka in _children(el, "aka"):
            a = _clean(f"{_text(aka, 'firstName')} {_text(aka, 'lastName')}")
            if a:
                aliases.append(a)
        dob = next((_date(d.text) for d in _children(el, "dateOfBirth") if _date(d.text)), None)
        yield {"reference": _text(el, "uid"), "name": name, "aliases": aliases[:20], "birth_date": dob,
               "country": ""}


PARSERS = {"un": un, "eu": eu, "ofac": ofac}
