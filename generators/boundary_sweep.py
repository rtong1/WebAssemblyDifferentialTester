#!/usr/bin/env python3
"""Generate numeric boundary modules."""
import argparse
import json
import struct
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def f32_hex_const(value: float) -> str:
    """Encode a Python float as a WAT f32 literal."""
    if value != value:
        return "nan:0x400000"
    if value == float("inf"):
        return "inf"
    if value == float("-inf"):
        return "-inf"
    return repr(value)


F32_BOUNDARY_VALUES = [
    ("zero", "f32.const 0.0"),
    ("neg_zero", "f32.const -0.0"),
    ("inf", "f32.const inf"),
    ("neg_inf", "f32.const -inf"),
    ("qnan_default", "f32.const nan"),
    ("qnan_payload_low", "f32.const nan:0x100000"),
    ("qnan_payload_mid", "f32.const nan:0x200000"),
    ("qnan_payload_high", "f32.const nan:0x7fffff"),
    ("neg_qnan", "f32.const -nan:0x200000"),
    ("snan", "f32.const nan:0x1"),
    ("i32_max_f32", "f32.const 0x1.fffffep+30"),
    ("i32_max_plus_one", "f32.const 0x1p+31"),
    ("i32_min_f32", "f32.const -0x1p+31"),
    ("i32_min_minus_ulp", "f32.const -0x1.000002p+31"),
    ("denorm_min_pos", "f32.const 0x1p-149"),
    ("denorm_max_pos", "f32.const 0x0.fffffep-126"),
    ("normal_min_pos", "f32.const 0x1p-126"),
    ("near_one", "f32.const 0x1.fffffep-1"),
]

F64_BOUNDARY_VALUES = [
    ("zero", "f64.const 0.0"),
    ("neg_zero", "f64.const -0.0"),
    ("inf", "f64.const inf"),
    ("neg_inf", "f64.const -inf"),
    ("qnan_default", "f64.const nan"),
    ("qnan_payload", "f64.const nan:0x4000000000000"),
    ("neg_qnan", "f64.const -nan:0x4000000000000"),
    ("snan", "f64.const nan:0x1"),
    ("i64_max_f64", "f64.const 0x1.fffffffffffffp+62"),
    ("i64_max_plus_one", "f64.const 0x1p+63"),
    ("i64_min_f64", "f64.const -0x1p+63"),
]


def gen_trunc_sat_modules(out_root):
    """One module per (op, value, observable_bits)."""
    modules = []
    for op_name, wat_op, src_typ, dst_typ in [
        ("trunc_sat_f32_s_to_i32", "i32.trunc_sat_f32_s", "f32", "i32"),
        ("trunc_sat_f32_u_to_i32", "i32.trunc_sat_f32_u", "f32", "i32"),
        ("trunc_sat_f64_s_to_i32", "i32.trunc_sat_f64_s", "f64", "i32"),
        ("trunc_sat_f64_u_to_i32", "i32.trunc_sat_f64_u", "f64", "i32"),
        ("trunc_sat_f32_s_to_i64", "i64.trunc_sat_f32_s", "f32", "i64"),
        ("trunc_sat_f64_s_to_i64", "i64.trunc_sat_f64_s", "f64", "i64"),
    ]:
        values = F32_BOUNDARY_VALUES if src_typ == "f32" else F64_BOUNDARY_VALUES
        for label, const_wat in values:
            ident = f"sat_{op_name}_{label}"
            wat_lines = [
                "(module",
                f"  (func (export \"f\") (result {dst_typ})",
                f"    {const_wat}",
                f"    {wat_op}",
                "  )",
                ")",
            ]
            modules.append((ident, "\n".join(wat_lines), dst_typ))
    return modules


def gen_nan_op_modules():
    """f32/f64 ops on NaN, returning bits."""
    modules = []
    nan_payloads_f32 = ["nan:0x100000", "nan:0x200000", "nan:0x7fffff",
                       "-nan:0x200000", "nan:0x1"]
    other_f32 = ["1.0", "0.0", "-0.0", "inf", "-inf"]

    for nan_form in nan_payloads_f32:
        for other in other_f32:
            for op in ["f32.add", "f32.sub", "f32.mul", "f32.div",
                       "f32.min", "f32.max", "f32.copysign"]:
                nan_label = nan_form.replace(":", "_").replace("-", "neg")
                other_label = other.replace("-", "neg").replace(".", "p")
                op_label = op.replace(".", "_")
                ident = f"nanop_{op_label}_{nan_label}_other_{other_label}"
                wat_lines = [
                    "(module",
                    "  (func (export \"f\") (result i32)",
                    f"    f32.const {nan_form}",
                    f"    f32.const {other}",
                    f"    {op}",
                    "    i32.reinterpret_f32",
                    "  )",
                    ")",
                ]
                modules.append((ident, "\n".join(wat_lines), "i32"))
    return modules


def gen_demote_promote_modules():
    """f32.demote_f64 / f64.promote_f32 NaN propagation."""
    modules = []
    for label, const_wat in F64_BOUNDARY_VALUES:
        if "nan" not in label and "qnan" not in label:
            continue
        ident = f"demote_{label}"
        wat_lines = [
            "(module",
            "  (func (export \"f\") (result i32)",
            f"    {const_wat}",
            "    f32.demote_f64",
            "    i32.reinterpret_f32",
            "  )",
            ")",
        ]
        modules.append((ident, "\n".join(wat_lines), "i32"))

    for label, const_wat in F32_BOUNDARY_VALUES:
        if "nan" not in label and "qnan" not in label:
            continue
        ident = f"promote_{label}"
        wat_lines = [
            "(module",
            "  (func (export \"f\") (result i64)",
            f"    {const_wat}",
            "    f64.promote_f32",
            "    i64.reinterpret_f64",
            "  )",
            ")",
        ]
        modules.append((ident, "\n".join(wat_lines), "i64"))
    return modules


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="corpus/targeted/boundary_sweep")
    args = ap.parse_args()

    out_root = PROJECT_ROOT / args.out_dir
    wat_dir = out_root / "wat"
    wasm_dir = out_root / "wasm"
    wat_dir.mkdir(parents=True, exist_ok=True)
    wasm_dir.mkdir(parents=True, exist_ok=True)

    for p in wat_dir.glob("*.wat"):
        p.unlink()
    for p in wasm_dir.glob("*.wasm"):
        p.unlink()

    all_modules = []
    all_modules.extend(gen_trunc_sat_modules(out_root))
    all_modules.extend(gen_nan_op_modules())
    all_modules.extend(gen_demote_promote_modules())

    manifest = {}
    written = 0
    skipped = 0

    for ident, wat_text, return_type in all_modules:
        wat_path = wat_dir / f"{ident}.wat"
        wasm_path = wasm_dir / f"{ident}.wasm"
        wat_path.write_text(wat_text + "\n")
        r = subprocess.run(
            ["wat2wasm", str(wat_path), "-o", str(wasm_path)],
            capture_output=True, text=True
        )
        if r.returncode != 0:
            wat_path.unlink()
            skipped += 1
            continue
        rel = str(wasm_path.relative_to(PROJECT_ROOT)).replace("\\", "/")
        manifest[rel] = {
            "export": "f", "args": [], "return_type": return_type,
        }
        written += 1

    (out_root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"boundary_sweep: wrote {written} modules; skipped {skipped}")
    print(f"  WAT: {wat_dir}")
    print(f"  WASM: {wasm_dir}")
    print(f"  Manifest: {out_root}/manifest.json")


if __name__ == "__main__":
    main()
