#!/usr/bin/env python3
"""Generate numeric edge-case modules."""
import json
import struct
import subprocess
import sys
from pathlib import Path


OUT_DIR = Path("corpus/targeted/numeric_edge_cases/wasm")
WAT_DIR = Path("corpus/targeted/numeric_edge_cases/wat")
MANIFEST_PATH = Path("corpus/targeted/numeric_edge_cases/manifest.json")


def f32_hex(v: float) -> str:
    """Format a float as f32 bits."""
    bits = struct.unpack(">I", struct.pack(">f", v))[0]
    return f"0x{bits:08x}"


def f64_hex(v: float) -> str:
    """Format a float as f64 bits."""
    bits = struct.unpack(">Q", struct.pack(">d", v))[0]
    return f"0x{bits:016x}"


def make_wat(func_name: str, body_lines: list, result_type: str = "f32") -> str:
    body = "\n    ".join(body_lines)
    return f"""(module
  (func (export "{func_name}") (result {result_type})
    {body}
  )
)
"""


def make_wat_binary_op(func_name: str, op: str, a_lit: str, b_lit: str,
                        param_type: str = "f32", result_type: str = "f32") -> str:
    return f"""(module
  (func (export "{func_name}") (result {result_type})
    ({param_type}.const {a_lit})
    ({param_type}.const {b_lit})
    ({result_type}.{op})
  )
)
"""



def build_cases() -> list:
    """
    Return list of (filename_stem, wat_source, export_name) tuples.
    """
    cases = []

    F32_NAN  = "nan"
    F32_INF  = "inf"
    F32_NINF = "-inf"
    F32_ZERO = "0.0"
    F32_NZERO = "-0.0"
    F64_NAN  = "nan"
    F64_INF  = "inf"

    for op in ("add", "sub", "mul", "div", "min", "max"):
        cases.append((
            f"f32_nan_{op}",
            make_wat_binary_op(f"f32_nan_{op}", op, F32_NAN, "1.0"),
            f"f32_nan_{op}",
        ))
        cases.append((
            f"f32_{op}_nan",
            make_wat_binary_op(f"f32_{op}_nan", op, "1.0", F32_NAN),
            f"f32_{op}_nan",
        ))

    for op in ("eq", "ne", "lt", "gt", "le", "ge"):
        cases.append((
            f"f32_nan_cmp_{op}",
            f"""(module
  (func (export "f32_nan_cmp_{op}") (result i32)
    (f32.const nan)
    (f32.const 1.0)
    (f32.{op})
  )
)
""",
            f"f32_nan_cmp_{op}",
        ))

    for (a, b, tag) in [
        (F32_INF,  "1.0",    "inf_add_one"),
        (F32_INF,  F32_INF,  "inf_add_inf"),
        (F32_INF,  F32_NINF, "inf_add_ninf"),
        (F32_INF,  F32_INF,  "inf_sub_inf"),
        (F32_NINF, F32_NINF, "ninf_add_ninf"),
        (F32_INF,  "0.0",    "inf_mul_zero"),
        (F32_INF,  F32_INF,  "inf_div_inf"),
    ]:
        op = "sub" if "sub" in tag else ("mul" if "mul" in tag else ("div" if "div" in tag else "add"))
        cases.append((tag, make_wat_binary_op(tag, op, a, b), tag))

    cases.append((
        "f32_one_div_inf",
        make_wat(
            "f32_one_div_inf",
            ["(f32.const 1.0)", "(f32.const inf)", "(f32.div)"],
        ),
        "f32_one_div_inf",
    ))
    cases.append((
        "f32_one_div_zero",
        make_wat(
            "f32_one_div_zero",
            ["(f32.const 1.0)", "(f32.const 0.0)", "(f32.div)"],
        ),
        "f32_one_div_zero",
    ))

    cases.append((
        "f32_neg_zero_neg",
        make_wat("f32_neg_zero_neg", ["(f32.const -0.0)", "(f32.neg)"]),
        "f32_neg_zero_neg",
    ))
    cases.append((
        "f32_neg_zero_abs",
        make_wat("f32_neg_zero_abs", ["(f32.const -0.0)", "(f32.abs)"]),
        "f32_neg_zero_abs",
    ))
    cases.append((
        "f32_neg_zero_sqrt",
        make_wat("f32_neg_zero_sqrt", ["(f32.const -0.0)", "(f32.sqrt)"]),
        "f32_neg_zero_sqrt",
    ))
    cases.append((
        "f32_neg_zero_eq",
        make_wat(
            "f32_neg_zero_eq",
            ["(f32.const -0.0)", "(f32.const 0.0)", "(f32.eq)"],
            result_type="i32",
        ),
        "f32_neg_zero_eq",
    ))
    cases.append((
        "f32_neg_zero_lt",
        make_wat(
            "f32_neg_zero_lt",
            ["(f32.const -0.0)", "(f32.const 0.0)", "(f32.lt)"],
            result_type="i32",
        ),
        "f32_neg_zero_lt",
    ))

    for op in ("add", "mul", "min", "max"):
        cases.append((
            f"f64_nan_{op}",
            make_wat_binary_op(f"f64_nan_{op}", op, F64_NAN, "1.0",
                               param_type="f64", result_type="f64"),
            f"f64_nan_{op}",
        ))
    cases.append((
        "f64_inf_sub_inf",
        make_wat_binary_op("f64_inf_sub_inf", "sub", F64_INF, F64_INF,
                           param_type="f64", result_type="f64"),
        "f64_inf_sub_inf",
    ))
    cases.append((
        "f64_sqrt_neg",
        make_wat("f64_sqrt_neg",
                 ["(f64.const -1.0)", "(f64.sqrt)"],
                 result_type="f64"),
        "f64_sqrt_neg",
    ))

    cases.append((
        "i32_max",
        make_wat("i32_max", ["(i32.const 2147483647)"], result_type="i32"),
        "i32_max",
    ))
    cases.append((
        "i32_min",
        make_wat("i32_min", ["(i32.const -2147483648)"], result_type="i32"),
        "i32_min",
    ))
    cases.append((
        "i32_max_plus1_wrap",
        make_wat(
            "i32_max_plus1_wrap",
            ["(i32.const 2147483647)", "(i32.const 1)", "(i32.add)"],
            result_type="i32",
        ),
        "i32_max_plus1_wrap",
    ))
    cases.append((
        "i32_min_minus1_wrap",
        make_wat(
            "i32_min_minus1_wrap",
            ["(i32.const -2147483648)", "(i32.const 1)", "(i32.sub)"],
            result_type="i32",
        ),
        "i32_min_minus1_wrap",
    ))

    cases.append((
        "i32_trunc_f32_max",
        make_wat(
            "i32_trunc_f32_max",
            ["(f32.const 2147483520.0)", "(i32.trunc_f32_s)"],
            result_type="i32",
        ),
        "i32_trunc_f32_max",
    ))
    cases.append((
        "f32_convert_i32_max",
        make_wat(
            "f32_convert_i32_max",
            ["(i32.const 2147483647)", "(f32.convert_i32_s)"],
            result_type="f32",
        ),
        "f32_convert_i32_max",
    ))
    cases.append((
        "f64_convert_i64_max",
        make_wat(
            "f64_convert_i64_max",
            ["(i64.const 9223372036854775807)", "(f64.convert_i64_s)"],
            result_type="f64",
        ),
        "f64_convert_i64_max",
    ))

    cases.append((
        "f32_subnormal_add",
        make_wat(
            "f32_subnormal_add",
            ["(f32.const 0x00000001)", "(f32.const 0x00000001)", "(f32.add)"],
        ),
        "f32_subnormal_add",
    ))
    cases.append((
        "f32_subnormal_mul",
        make_wat(
            "f32_subnormal_mul",
            ["(f32.const 0x00000001)", "(f32.const 2.0)", "(f32.mul)"],
        ),
        "f32_subnormal_mul",
    ))

    return cases



def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    WAT_DIR.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)

    cases = build_cases()
    manifest = {}
    written = 0
    failed = 0

    for stem, wat_src, export_name in cases:
        wat_path = WAT_DIR / f"{stem}.wat"
        wasm_path = OUT_DIR / f"{stem}.wasm"

        wat_path.write_text(wat_src, encoding="utf-8")

        result = subprocess.run(
            ["wat2wasm", str(wat_path), "-o", str(wasm_path)],
            capture_output=True, text=True,
        )
        if result.returncode != 0:
            print(f"  [FAIL] {stem}: {result.stderr.strip()}")
            failed += 1
            continue

        manifest[str(wasm_path).replace("\\", "/")] = export_name
        written += 1

    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    print(f"Generated {written} edge-case modules (failed: {failed})")
    print(f"Manifest: {MANIFEST_PATH}  ({len(manifest)} entries)")


if __name__ == "__main__":
    main()
