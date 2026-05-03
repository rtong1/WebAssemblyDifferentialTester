"""
Bit-exact float encoding shared between the Python pipeline and the JS
browser harness (runners/_harness.py).

Why this exists: the WASM spec leaves NaN payload bits implementation-
defined. To detect cross-runtime NaN canonicalization divergence, we
must compare raw IEEE-754 bit patterns rather than Python/JS float
values (which collapse all NaNs to a single equivalence class).

Encoding format (must stay in sync with HARNESS_JS):
- "f32:0x<8hex>"   raw 32-bit IEEE-754 bits (low byte first not relevant; hex)
- "f64:0x<16hex>"  raw 64-bit IEEE-754 bits
- "i64:0x<16hex>"  two's-complement 64-bit
"""
import struct
from typing import Optional, Tuple


F32_PREFIX = "f32:0x"
F64_PREFIX = "f64:0x"
I64_PREFIX = "i64:0x"


def f32_to_bits_str(x: float) -> str:
    """Encode a Python float as f32 IEEE-754 bits (after narrowing)."""
    bits = struct.unpack(">I", struct.pack(">f", x))[0]
    return f"{F32_PREFIX}{bits:08x}"


def f64_to_bits_str(x: float) -> str:
    bits = struct.unpack(">Q", struct.pack(">d", x))[0]
    return f"{F64_PREFIX}{bits:016x}"


def i64_to_bits_str(x: int) -> str:
    """Encode a Python int as 64-bit two's complement."""
    if x < 0:
        x += 1 << 64
    x &= (1 << 64) - 1
    return f"{I64_PREFIX}{x:016x}"


def is_bits_str(s: str) -> bool:
    if not isinstance(s, str):
        return False
    return s.startswith(F32_PREFIX) or s.startswith(F64_PREFIX) or s.startswith(I64_PREFIX)


def parse_bits_str(s: str) -> Optional[Tuple[str, int]]:
    """
    Parse "f32:0x...", "f64:0x...", "i64:0x..." back into (kind, bits).
    Returns None if the string is not in this format.
    """
    if not isinstance(s, str):
        return None
    for prefix, kind in ((F32_PREFIX, "f32"), (F64_PREFIX, "f64"), (I64_PREFIX, "i64")):
        if s.startswith(prefix):
            try:
                return kind, int(s[len(prefix):], 16)
            except ValueError:
                return None
    return None
