#!/usr/bin/env python3
"""Parse Wasm binaries at section granularity."""
from typing import List, Tuple


WASM_MAGIC = b"\x00asm"
WASM_VERSION = b"\x01\x00\x00\x00"
HEADER = WASM_MAGIC + WASM_VERSION


SECTION_NAMES = {
    0: "custom",
    1: "type",
    2: "import",
    3: "function",
    4: "table",
    5: "memory",
    6: "global",
    7: "export",
    8: "start",
    9: "element",
    10: "code",
    11: "data",
    12: "data_count",
}


class Section:
    __slots__ = ("id", "payload")

    def __init__(self, sec_id: int, payload: bytes):
        self.id = sec_id
        self.payload = bytes(payload)

    def __repr__(self) -> str:
        name = SECTION_NAMES.get(self.id, f"id{self.id}")
        return f"Section({name}, {len(self.payload)}B)"


def read_uleb128(data: bytes, offset: int) -> Tuple[int, int]:
    """Decode an unsigned LEB128 starting at offset. Returns (value, new_offset)."""
    result = 0
    shift = 0
    while True:
        if offset >= len(data):
            raise ValueError("LEB128 ran past end of buffer")
        b = data[offset]
        offset += 1
        result |= (b & 0x7F) << shift
        if (b & 0x80) == 0:
            return result, offset
        shift += 7
        if shift > 35:
            raise ValueError("LEB128 too long for u32")


def write_uleb128(value: int) -> bytes:
    if value < 0:
        raise ValueError("uleb128 cannot encode negative values")
    out = bytearray()
    while True:
        b = value & 0x7F
        value >>= 7
        if value:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def parse_sections(wasm_bytes: bytes) -> List[Section]:
    """Parse a wasm module into a list of Section objects (header stripped)."""
    if not wasm_bytes.startswith(HEADER):
        raise ValueError("not a wasm module: bad magic/version")

    sections: List[Section] = []
    i = len(HEADER)
    n = len(wasm_bytes)

    while i < n:
        sec_id = wasm_bytes[i]
        i += 1
        size, i = read_uleb128(wasm_bytes, i)
        if i + size > n:
            raise ValueError(f"section {sec_id} claims {size}B but only {n-i}B left")
        payload = wasm_bytes[i:i + size]
        sections.append(Section(sec_id, payload))
        i += size

    return sections


def emit_sections(sections: List[Section]) -> bytes:
    """Emit a wasm module from a list of Section objects, with header."""
    out = bytearray(HEADER)
    for s in sections:
        out.append(s.id)
        out.extend(write_uleb128(len(s.payload)))
        out.extend(s.payload)
    return bytes(out)


def roundtrip_check(wasm_bytes: bytes) -> bool:
    """Return True iff parse_sections + emit_sections reproduces the input bytes."""
    return emit_sections(parse_sections(wasm_bytes)) == wasm_bytes
