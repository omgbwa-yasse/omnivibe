"""Password protection of the PDFs drawn by the core writer (modules.documents.pdf): PDF standard security handler,
revision 4, AES-128 (ISO 32000-1 §7.6.3). The writer's output is regular (`N 0 obj … endobj`, one stream per content
object, one literal Title string), so it is re-serialized here with every stream and string encrypted."""

from __future__ import annotations

import hashlib
import os
import re

from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

PAD = bytes.fromhex("28BF4E5E4E758A4164004E56FFFA01082E2E00B6D0683E802F0CA9FE6453697A")
PERMS = -3904  # print allowed (bits 3, 12), copy and modification refused


def _rc4(key: bytes, data: bytes) -> bytes:
    s, j = list(range(256)), 0
    for i in range(256):
        j = (j + s[i] + key[i % len(key)]) % 256
        s[i], s[j] = s[j], s[i]
    i = j = 0
    out = bytearray()
    for b in data:
        i = (i + 1) % 256
        j = (j + s[i]) % 256
        s[i], s[j] = s[j], s[i]
        out.append(b ^ s[(s[i] + s[j]) % 256])
    return bytes(out)


def _pad(pw: str) -> bytes:
    return (pw.encode("latin-1", "replace") + PAD)[:32]


def _owner_entry(owner: str, user: str) -> bytes:
    key = hashlib.md5(_pad(owner)).digest()
    for _ in range(50):
        key = hashlib.md5(key).digest()
    out = _rc4(key, _pad(user))
    for i in range(1, 20):
        out = _rc4(bytes(b ^ i for b in key), out)
    return out


def file_key(user: str, o: bytes, doc_id: bytes) -> bytes:
    key = hashlib.md5(_pad(user) + o + PERMS.to_bytes(4, "little", signed=True) + doc_id).digest()
    for _ in range(50):
        key = hashlib.md5(key).digest()
    return key


def _user_entry(key: bytes, doc_id: bytes) -> bytes:
    out = _rc4(key, hashlib.md5(PAD + doc_id).digest())
    for i in range(1, 20):
        out = _rc4(bytes(b ^ i for b in key), out)
    return out + b"\x00" * 16


def _aes(key: bytes, num: int, data: bytes) -> bytes:
    k = hashlib.md5(key + num.to_bytes(3, "little") + b"\x00\x00" + b"sAlT").digest()
    iv = os.urandom(16)
    padder = padding.PKCS7(128).padder()
    enc = Cipher(algorithms.AES(k), modes.CBC(iv)).encryptor()
    return iv + enc.update(padder.update(data) + padder.finalize()) + enc.finalize()


def _unescape(raw: bytes) -> bytes:
    return re.sub(rb"\\([\\()])", rb"\1", raw)


OBJ = re.compile(rb"(\d+) 0 obj\n(.*?)\nendobj\n", re.S)


def protect(pdf: bytes, user_password: str) -> bytes:
    """Encrypt `pdf` (core writer output): opening it asks for `user_password`."""
    doc_id = os.urandom(16)
    o = _owner_entry(os.urandom(16).hex(), user_password)
    key = file_key(user_password, o, doc_id)
    objects = []
    for m in OBJ.finditer(pdf):
        num, body = int(m.group(1)), m.group(2)
        if b"\nstream\n" in body:
            head, rest = body.split(b"\nstream\n", 1)
            data = _aes(key, num, rest.rsplit(b"\nendstream", 1)[0])
            head = re.sub(rb"/Length \d+", b"/Length %d" % len(data), head)
            body = head + b"\nstream\n" + data + b"\nendstream"
        else:
            body = re.sub(
                rb"\((?:\\.|[^\\)])*\)",
                lambda s, num=num: b"<" + _aes(key, num, _unescape(s.group(0)[1:-1])).hex().encode() + b">",
                body,
            )
        objects.append(body)
    trailer = re.search(rb"/Root (\d+) 0 R /Info (\d+) 0 R", pdf)
    objects.append(
        b"<< /Filter /Standard /V 4 /R 4 /Length 128 /P %d /O <%s> /U <%s> "
        b"/CF << /StdCF << /CFM /AESV2 /AuthEvent /DocOpen /Length 16 >> >> /StmF /StdCF /StrF /StdCF >>"
        % (PERMS, o.hex().encode(), _user_entry(key, doc_id).hex().encode())
    )
    out = bytearray(b"%PDF-1.6\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for i, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % i + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    out += b"".join(b"%010d 00000 n \n" % x for x in offsets)
    out += (
        b"trailer << /Size %d /Root %s 0 R /Info %s 0 R /Encrypt %d 0 R /ID [<%s> <%s>] >>\nstartxref\n%d\n%%%%EOF\n"
        % (
            len(objects) + 1,
            trailer.group(1),
            trailer.group(2),
            len(objects),
            doc_id.hex().encode(),
            doc_id.hex().encode(),
            xref,
        )
    )
    return bytes(out)
