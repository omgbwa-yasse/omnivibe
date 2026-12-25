"""HL7 v2 and ASTM E1394 readers: only what a results message carries (sample number, test code, value, unit,
flag). Both return [{"sample": "LAB-…", "results": [{"code", "value", "unit", "flag"}]}]."""
from __future__ import annotations

import re

STX, ETX, ETB, EOT, ENQ, CR, LF = "\x02", "\x03", "\x17", "\x04", "\x05", "\r", "\n"
VT, FS = "\x0b", "\x1c"


class ParseError(ValueError):
    pass


def _segments(text: str) -> list[str]:
    return [s for s in re.split(r"\r\n|\r|\n", text.strip(VT + FS + CR + LF + " ")) if s.strip()]


def hl7(text: str) -> tuple[list[dict], dict]:
    """ORU^R01: OBR-3 (filler) or OBR-2 (placer) or SPM-2 is the sample; OBX-3.1 the code, OBX-5 the value."""
    segs = _segments(text)
    if not segs or not segs[0].startswith("MSH"):
        raise ParseError("Message HL7 sans segment MSH.")
    fs = segs[0][3]
    cs = segs[0][4] if len(segs[0]) > 4 else "^"
    msh = segs[0].split(fs)
    header = {"control_id": msh[9] if len(msh) > 9 else "", "type": msh[8] if len(msh) > 8 else "",
              "version": msh[11] if len(msh) > 11 else "2.5"}
    out: list[dict] = []
    cur: dict | None = None
    for s in segs[1:]:
        f = s.split(fs)
        tag = f[0]
        if tag in ("OBR", "SPM"):
            idx = (3, 2) if tag == "OBR" else (2,)
            sample = next((f[i].split(cs)[0] for i in idx if len(f) > i and f[i].split(cs)[0]), "")
            if tag == "SPM" and cur and cur["sample"]:
                continue
            cur = {"sample": sample.strip(), "results": []}
            out.append(cur)
        elif tag == "OBX":
            if cur is None:
                cur = {"sample": "", "results": []}
                out.append(cur)
            code = f[3].split(cs)[0] if len(f) > 3 else ""
            cur["results"].append({"code": code.strip(), "value": (f[5] if len(f) > 5 else "").strip(),
                                   "unit": (f[6].split(cs)[0] if len(f) > 6 else "").strip(),
                                   "flag": (f[8] if len(f) > 8 else "").strip()})
    return [o for o in out if o["results"]], header


def ack(header: dict, ok: bool = True, text: str = "") -> str:
    """The HL7 acknowledgement the analyser waits for (AA accepted, AE error)."""
    from django.utils import timezone
    now = timezone.now().strftime("%Y%m%d%H%M%S")
    v = header.get("version") or "2.5"
    return (f"MSH|^~\\&|OMNI|LAB|||{now}||ACK^R01|ACK{now}|P|{v}\r"
            f"MSA|{'AA' if ok else 'AE'}|{header.get('control_id', '')}|{text[:80]}\r")


def _unframe(text: str) -> str:
    """Remove the ASTM low-level framing: <STX>n…<ETX|ETB>cc<CR><LF>, ENQ / EOT, joining split records."""
    if STX not in text:
        return text
    body = []
    for frame in text.split(STX)[1:]:
        end = min((i for i in (frame.find(ETX), frame.find(ETB)) if i >= 0), default=len(frame))
        chunk = frame[:end]
        if chunk[:1].isdigit():
            chunk = chunk[1:]
        body.append(chunk)
    return "".join(body)


def astm(text: str) -> tuple[list[dict], dict]:
    """H, P, O (field 3: specimen id), R (field 3: ^^^code, 4: value, 5: unit, 7: flag), L."""
    text = _unframe(text.replace(ENQ, "").replace(EOT, ""))
    recs = [r for r in re.split(r"\r\n|\r|\n", text) if r.strip()]
    if not recs or not recs[0].lstrip("0123456789").startswith("H"):
        raise ParseError("Message ASTM sans enregistrement H.")
    first = recs[0].lstrip("0123456789")
    fs = first[1]
    rs = first[2] if len(first) > 2 else "\\"
    cs = first[3] if len(first) > 3 else "^"
    out: list[dict] = []
    cur: dict | None = None
    for r in recs[1:]:
        r = r.lstrip("0123456789")
        f = r.split(fs)
        tag = f[0][:1]
        if tag == "O":
            sample = (f[2] if len(f) > 2 else "").split(rs)[0].split(cs)[0]
            cur = {"sample": sample.strip(), "results": []}
            out.append(cur)
        elif tag == "R" and cur is not None:
            parts = (f[2] if len(f) > 2 else "").split(cs)
            code = next((p for p in reversed(parts[:4]) if p.strip()), "")
            cur["results"].append({"code": code.strip(), "value": (f[3] if len(f) > 3 else "").split(cs)[0].strip(),
                                   "unit": (f[4] if len(f) > 4 else "").strip(),
                                   "flag": (f[6] if len(f) > 6 else "").strip()})
    return [o for o in out if o["results"]], {}


def parse(protocol: str, text: str) -> tuple[list[dict], dict]:
    return hl7(text) if protocol == "hl7" else astm(text)
