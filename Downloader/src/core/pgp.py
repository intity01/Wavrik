"""Check a detached OpenPGP signature made with a known RSA key. Only public values are used here."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

# DigestInfo prefixes from RFC 8017, section 9.2, by OpenPGP hash number.
_HASHES = {
    8: ("sha256", bytes.fromhex("3031300d060960864801650304020105000420")),
    10: ("sha512", bytes.fromhex("3051300d060960864801650304020305000440")),
}
_SIGNATURE, _VERSION, _BINARY, _RSA = 2, 4, 0, 1


@dataclass(frozen=True)
class PublicKey:
    modulus: int
    exponent: int = 65537


@dataclass(frozen=True)
class _Signature:
    hash_number: int
    signed_part: bytes
    value: int


def _body(packet: bytes) -> bytes:
    """The contents of one signature packet, which must fill the whole file."""
    head = packet[0]
    if head & 0xC0 != 0x80 or (head >> 2) & 15 != _SIGNATURE or head & 3 == 3:
        raise ValueError("not a signature")
    size = 1 << (head & 3)
    body = packet[1 + size:]
    if len(body) != int.from_bytes(packet[1:1 + size], "big"):
        raise ValueError("wrong length")
    return body


def _parse(packet: bytes) -> _Signature:
    body = _body(packet)
    if tuple(body[:3]) != (_VERSION, _BINARY, _RSA) or body[3] not in _HASHES:
        raise ValueError("unknown signature type")
    end = 6 + int.from_bytes(body[4:6], "big")
    value = end + 2 + int.from_bytes(body[end:end + 2], "big") + 2  # Skip the unsigned part and the two check bytes.
    bits = int.from_bytes(body[value:value + 2], "big")
    number = body[value + 2:]
    if len(number) != (bits + 7) // 8:
        raise ValueError("wrong length")
    return _Signature(body[3], body[:end], int.from_bytes(number, "big"))


def is_signed(data: bytes, packet: bytes, key: PublicKey) -> bool:
    """True when `packet` is a signature of exactly `data` by `key`."""
    try:
        signature = _parse(packet)
    except (ValueError, IndexError):
        return False
    name, prefix = _HASHES[signature.hash_number]
    part = signature.signed_part
    digest = hashlib.new(name, data + part + b"\x04\xff" + len(part).to_bytes(4, "big")).digest()
    size = (key.modulus.bit_length() + 7) // 8
    tail = b"\x00" + prefix + digest
    expected = b"\x00\x01" + b"\xff" * (size - 2 - len(tail)) + tail
    if not 0 < signature.value < key.modulus:
        return False
    return pow(signature.value, key.exponent, key.modulus).to_bytes(size, "big") == expected


# yt-dlp's release key, fingerprint AC0C BBE6 848D 6A87 3464 AF4E 57CF 6593 3B5A 7581.
YT_DLP_KEY = PublicKey(int(
    "f4ac5f738c63c0b74b6196de42d5e6f371c0155fb35bd6ff9ea908e4f961197531135428375803399e002b947766fdf66acd480efa9018ac1eb418a7a0edf7d4"
    "0dff92d1714a11975e44b61e01aaaa2a14a26d56a50e3bce04ecedbb75bad3b1cb113400a80ef04cfb88b765aa9a92fad0d21ccabdbb2f1aa681d37798dbd9da"
    "22cef9b3f49ca47f0be3e013d1f8cadcb00dad76cccc7a3e66429d538e3aee97644166754c71750f5f143a9df4b701298d8b0ce712628d6c698d185a26561edc"
    "d5a19bb590ece39d2e458eaff204724b2260c7ee93711e6eecfcf9dababa66405b4316bba4b7eda58439e9294986aff23fdc81ea1ff5fef673e84b8ba2a90e47"
    "a5b941f012bee167e96a2120ef92e7bee38f7d920f298c976bfd00ed0a2333080eac3f3ca334fe54290a92427e8a35d9ee01cd8e670169474a2bb7c320439823"
    "adcbc9ce905a41904e28057df4945d61c308ef5a5cd84fdde8ea15680632d094b2b6e4709916b9663bab9011cbfd391db48cdcae0353d7aab67c66895d5643c9"
    "d7b88f49809411be1e4f4e49f2e4bb71ab3726aaf58ef538c705baecd7804f10ef5f717c4a2ff08505bcd70d2bef02002b76aaa53289dc43fca271395f2faab3"
    "27c10a162a96d7840c4dd027e92bae653a1d5c24e2227c284fb5a38ee14f28a76f7c7d463f86e7a9dcd39f32f10920c812d7f27cfb085fef4623b26493fcd98d",
    16,
))
