"""RFC 3161 Time-Stamp Protocol: request in DER, minimal reading of the answer (status, TSTInfo).

The answer's CMS signature is not checked here (no ASN.1 library in Omni): we check the status, that the
token's message imprint is our hash and that the nonce is ours, and keep the token as received. Anyone can
check it fully with `openssl ts -verify -data journal.json -in horodatage.tsr -CAfile <TSA chain>`.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import secrets

SHA256_OID = "2.16.840.1.101.3.4.2.1"
TSTINFO_OID = "1.2.840.113549.1.9.16.1.4"
SIGNED_DATA_OID = "1.2.840.113549.1.7.2"
DEMO_POLICY = "1.3.6.1.4.1.99999.1.1"     # private arc, marks the demo tokens


class TspError(Exception):
    pass


# ── DER encoding ──────────────────────────────────────────────────────────────────────────────
def _len(n: int) -> bytes:
    if n < 0x80:
        return bytes([n])
    b = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return bytes([0x80 | len(b)]) + b


def tlv(tag: int, value: bytes) -> bytes:
    return bytes([tag]) + _len(len(value)) + value


def integer(n: int) -> bytes:
    b = n.to_bytes(max(1, (n.bit_length() + 8) // 8), "big", signed=True)
    return tlv(0x02, b)


def oid(dotted: str) -> bytes:
    parts = [int(x) for x in dotted.split(".")]
    out = bytes([40 * parts[0] + parts[1]])
    for p in parts[2:]:
        chunk = [p & 0x7F]
        p >>= 7
        while p:
            chunk.insert(0, 0x80 | (p & 0x7F))
            p >>= 7
        out += bytes(chunk)
    return tlv(0x06, out)


def seq(*items: bytes) -> bytes:
    return tlv(0x30, b"".join(items))


def imprint(digest: bytes) -> bytes:
    return seq(seq(oid(SHA256_OID), b"\x05\x00"), tlv(0x04, digest))


def request(digest: bytes, nonce: int) -> bytes:
    """TimeStampReq v1 with the SHA-256 imprint, a nonce, and certReq TRUE."""
    return seq(integer(1), imprint(digest), integer(nonce), b"\x01\x01\xff")


def new_nonce() -> int:
    return secrets.randbits(63)


# ── DER decoding ──────────────────────────────────────────────────────────────────────────────
class Node:
    __slots__ = ("tag", "value", "children")

    def __init__(self, tag, value, children):
        self.tag, self.value, self.children = tag, value, children


def parse(data: bytes, depth: int = 0) -> list[Node]:
    if depth > 40:
        raise TspError("Structure trop profonde.")
    out, i = [], 0
    while i < len(data):
        tag = data[i]
        if i + 1 >= len(data):
            raise TspError("Réponse tronquée.")
        n = data[i + 1]
        i += 2
        if n & 0x80:
            k = n & 0x7F
            if k == 0 or k > 4:
                raise TspError("Longueur invalide.")
            n = int.from_bytes(data[i:i + k], "big")
            i += k
        value = data[i:i + n]
        if len(value) != n:
            raise TspError("Réponse tronquée.")
        i += n
        children = parse(value, depth + 1) if tag & 0x20 else None
        out.append(Node(tag, value, children))
    return out


def _oid_str(value: bytes) -> str:
    first = value[0]
    parts, n = [first // 40, first % 40], 0
    for b in value[1:]:
        n = (n << 7) | (b & 0x7F)
        if not b & 0x80:
            parts.append(n)
            n = 0
    return ".".join(map(str, parts))


def _int(node: Node) -> int:
    return int.from_bytes(node.value, "big", signed=True)


def _gen_time(value: bytes) -> dt.datetime:
    s = value.decode("ascii").rstrip("Z")
    main, _, frac = s.partition(".")
    t = dt.datetime.strptime(main, "%Y%m%d%H%M%S")
    if frac:
        t = t.replace(microsecond=int(frac[:6].ljust(6, "0")))
    return t.replace(tzinfo=dt.UTC)


def _find_tstinfo(nodes: list[Node]) -> bytes | None:
    """The eContent of the SignedData: an OCTET STRING right after the id-ct-TSTInfo OID."""
    for parent in nodes:
        kids = parent.children or []
        for a, b in zip(kids, kids[1:], strict=False):
            if a.tag == 0x06 and _oid_str(a.value) == TSTINFO_OID and b.tag == 0xA0 and b.children:
                inner = b.children[0]
                if inner.tag == 0x04:
                    return inner.value
        found = _find_tstinfo(kids)
        if found:
            return found
    return None


def read(resp: bytes, digest: bytes, nonce: int | None) -> dict:
    """Check a TimeStampResp; returns {gen_time, serial, policy, demo}."""
    top = parse(resp)
    if len(top) != 1 or top[0].tag != 0x30 or not top[0].children:
        raise TspError("Réponse d'horodatage illisible.")
    status_info = top[0].children[0]
    status = _int(status_info.children[0]) if status_info.children else 2
    if status not in (0, 1):
        texts = [c.value.decode("utf-8", "replace") for c in (status_info.children[1].children or [])] \
            if len(status_info.children) > 1 and status_info.children[1].tag == 0x30 else []
        raise TspError("Horodatage refusé par l'autorité" + (f" : {' '.join(texts)}" if texts else "."))
    if len(top[0].children) < 2:
        raise TspError("L'autorité n'a pas rendu de jeton.")
    raw = _find_tstinfo(top[0].children[1:])
    if raw is None:
        raise TspError("Jeton d'horodatage sans TSTInfo.")
    t = parse(raw)[0].children
    policy = _oid_str(t[1].value)
    mi = t[2].children
    if _oid_str(mi[0].children[0].value) != SHA256_OID or mi[1].value != digest:
        raise TspError("L'empreinte horodatée n'est pas celle du document.")
    serial, gen = _int(t[3]), _gen_time(t[4].value)
    got_nonce = next((_int(n) for n in t[5:] if n.tag == 0x02), None)
    if nonce is not None and got_nonce != nonce:
        raise TspError("Le nonce de la réponse ne correspond pas.")
    return {"gen_time": gen, "serial": str(serial), "policy": policy, "demo": policy == DEMO_POLICY}


def demo_response(req: bytes, serial: int) -> bytes:
    """A TimeStampResp made on the server, unsigned, with the demo policy: same shape as a real one."""
    r = parse(req)[0].children
    digest, nonce = r[1].children[1].value, _int(r[2])
    now = dt.datetime.now(dt.UTC).strftime("%Y%m%d%H%M%S") + "Z"
    tst = seq(integer(1), oid(DEMO_POLICY), imprint(digest), integer(serial), tlv(0x18, now.encode()),
              integer(nonce))
    signed = seq(integer(3), tlv(0x31, b""), seq(oid(TSTINFO_OID), tlv(0xA0, tlv(0x04, tst))), tlv(0x31, b""))
    token = seq(oid(SIGNED_DATA_OID), tlv(0xA0, signed))
    return seq(seq(integer(0)), token)


def tsa_subject(resp: bytes) -> str:
    """Subject of the TSA certificate carried in the token, if the provider sent it (certReq TRUE)."""
    try:
        from cryptography.hazmat.primitives.serialization import pkcs7
        token = parse(resp)[0].children[1]
        der = tlv(token.tag, token.value)
        certs = pkcs7.load_der_pkcs7_certificates(der)
        return certs[0].subject.rfc4514_string()[:300] if certs else ""
    except Exception:
        return ""


def sha256(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()
