#!/usr/bin/env python3
"""Generate validator-stress modules."""
import argparse
import itertools
import json
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

NUMERIC_TYPES = ["i32", "i64", "f32", "f64"]


def const_for(typ):
    return {"i32": "i32.const 0", "i64": "i64.const 0",
            "f32": "f32.const 0", "f64": "f64.const 0"}[typ]


def wat_header(result_typ):
    if result_typ is None:
        return "(module\n  (func (export \"f\")"
    return f"(module\n  (func (export \"f\") (result {result_typ})"


def wat_footer():
    return "  )\n)"


def gen_unreach_select(result_typ, prelude_count, prelude_typ, with_select_type):
    """Generate unreachable/select cases."""
    body = []
    for _ in range(prelude_count):
        body.append(f"    {const_for(prelude_typ)}")
    body.append("    unreachable")
    if with_select_type:
        body.append(f"    select (result {result_typ})")
    else:
        body.append("    select")
    body.append(f"    drop" if result_typ != "i32" else "    drop")
    body.append(f"    {const_for(result_typ)}")
    return body


def gen_unreach_brif_select(result_typ, prelude_count, prelude_typ):
    """Generate unreachable/br_if/select cases."""
    body = []
    for _ in range(prelude_count):
        body.append(f"    {const_for(prelude_typ)}")
    body.append("    unreachable")
    body.append("    br_if 0")
    body.append("    select")
    body.append(f"    drop")
    body.append(f"    {const_for(result_typ)}")
    return body


def gen_block_unreach_polymorphic(result_typ, inner_typ):
    """Generate block/unreachable cases."""
    body = []
    body.append(f"    block (result {inner_typ})")
    body.append("      unreachable")
    body.append(f"      {const_for(inner_typ)}")
    body.append("    end")
    if inner_typ != result_typ:
        body.append(f"    drop")
        body.append(f"    {const_for(result_typ)}")
    return body


def gen_loop_brif_unreach(result_typ):
    """Generate loop/br_if cases."""
    body = []
    body.append(f"    loop (result {result_typ})")
    body.append("      i32.const 0")
    body.append("      br_if 0")
    body.append("      unreachable")
    body.append("    end")
    return body


def gen_if_unreach(result_typ, then_unreach, else_unreach):
    """if/else where one or both branches are unreachable."""
    body = []
    body.append("    i32.const 1")
    body.append(f"    if (result {result_typ})")
    if then_unreach:
        body.append("      unreachable")
    else:
        body.append(f"      {const_for(result_typ)}")
    body.append("    else")
    if else_unreach:
        body.append("      unreachable")
    else:
        body.append(f"      {const_for(result_typ)}")
    body.append("    end")
    return body


def gen_br_table_unreach(result_typ):
    """br_table reaches a label, then dead code."""
    body = []
    body.append(f"    block (result {result_typ})")
    body.append(f"      {const_for(result_typ)}")
    body.append("      i32.const 0")
    body.append("      br_table 0")
    body.append("    end")
    return body


def gen_return_then_dead(result_typ, dead_op):
    """return halts execution; dead_op tests if validator accepts garbage after."""
    body = []
    body.append(f"    {const_for(result_typ)}")
    body.append("    return")
    if dead_op == "select":
        body.append("    select")
    elif dead_op == "drop":
        body.append("    drop")
    elif dead_op == "br":
        body.append("    br 0")
    elif dead_op == "double_unreach":
        body.append("    unreachable")
        body.append("    unreachable")
    return body


def gen_nested_unreach(result_typ, depth):
    """Nested blocks each containing unreachable."""
    body = []
    for d in range(depth):
        body.append(f"    block (result {result_typ})")
    body.append("    unreachable")
    for _ in range(depth):
        body.append("    end")
    return body


def write_module(out_dir_wat, out_dir_wasm, ident, result_typ, body, manifest):
    wat = []
    if result_typ is None:
        wat.append("(module")
        wat.append(f"  (func (export \"f\")")
    else:
        wat.append("(module")
        wat.append(f"  (func (export \"f\") (result {result_typ})")
    wat.extend(body)
    wat.append("  )")
    wat.append(")")
    wat_text = "\n".join(wat) + "\n"

    wat_path = out_dir_wat / f"{ident}.wat"
    wasm_path = out_dir_wasm / f"{ident}.wasm"
    wat_path.write_text(wat_text)

    r = subprocess.run(
        ["wat2wasm", str(wat_path), "-o", str(wasm_path)],
        capture_output=True, text=True
    )
    if r.returncode != 0:
        wat_path.unlink()
        return False, r.stderr.strip()

    rel = str(wasm_path.relative_to(PROJECT_ROOT)).replace("\\", "/")
    manifest[rel] = {"export": "f", "args": []}
    return True, ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="corpus/targeted/validator_stress")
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

    manifest = {}
    skipped = 0
    written = 0

    for result_typ, prelude_typ, prelude_count, with_type in itertools.product(
        NUMERIC_TYPES, NUMERIC_TYPES, [0, 1, 2, 3], [False, True]
    ):
        ident = f"f1_unreach_select_{result_typ}_{prelude_typ}_p{prelude_count}_t{int(with_type)}"
        body = gen_unreach_select(result_typ, prelude_count, prelude_typ, with_type)
        ok, _ = write_module(wat_dir, wasm_dir, ident, result_typ, body, manifest)
        if ok:
            written += 1
        else:
            skipped += 1

    for result_typ, prelude_typ, prelude_count in itertools.product(
        NUMERIC_TYPES, NUMERIC_TYPES, [0, 1, 2, 3]
    ):
        ident = f"f2_unreach_brif_select_{result_typ}_{prelude_typ}_p{prelude_count}"
        body = gen_unreach_brif_select(result_typ, prelude_count, prelude_typ)
        ok, _ = write_module(wat_dir, wasm_dir, ident, result_typ, body, manifest)
        if ok:
            written += 1
        else:
            skipped += 1

    for result_typ, inner_typ in itertools.product(NUMERIC_TYPES, NUMERIC_TYPES):
        ident = f"f3_block_unreach_{result_typ}_{inner_typ}"
        body = gen_block_unreach_polymorphic(result_typ, inner_typ)
        ok, _ = write_module(wat_dir, wasm_dir, ident, result_typ, body, manifest)
        if ok:
            written += 1
        else:
            skipped += 1

    for result_typ in NUMERIC_TYPES:
        ident = f"f4_loop_brif_unreach_{result_typ}"
        body = gen_loop_brif_unreach(result_typ)
        ok, _ = write_module(wat_dir, wasm_dir, ident, result_typ, body, manifest)
        if ok:
            written += 1
        else:
            skipped += 1

    for result_typ, then_u, else_u in itertools.product(
        NUMERIC_TYPES, [False, True], [False, True]
    ):
        if not (then_u or else_u):
            continue  # skip cases with no unreachable
        ident = f"f5_if_unreach_{result_typ}_t{int(then_u)}_e{int(else_u)}"
        body = gen_if_unreach(result_typ, then_u, else_u)
        ok, _ = write_module(wat_dir, wasm_dir, ident, result_typ, body, manifest)
        if ok:
            written += 1
        else:
            skipped += 1

    for result_typ in NUMERIC_TYPES:
        ident = f"f6_brtable_unreach_{result_typ}"
        body = gen_br_table_unreach(result_typ)
        ok, _ = write_module(wat_dir, wasm_dir, ident, result_typ, body, manifest)
        if ok:
            written += 1
        else:
            skipped += 1

    for result_typ, dead_op in itertools.product(
        NUMERIC_TYPES, ["select", "drop", "br", "double_unreach"]
    ):
        ident = f"f7_return_dead_{result_typ}_{dead_op}"
        body = gen_return_then_dead(result_typ, dead_op)
        ok, _ = write_module(wat_dir, wasm_dir, ident, result_typ, body, manifest)
        if ok:
            written += 1
        else:
            skipped += 1

    for result_typ, depth in itertools.product(NUMERIC_TYPES, [1, 2, 3, 4]):
        ident = f"f8_nested_unreach_{result_typ}_d{depth}"
        body = gen_nested_unreach(result_typ, depth)
        ok, _ = write_module(wat_dir, wasm_dir, ident, result_typ, body, manifest)
        if ok:
            written += 1
        else:
            skipped += 1

    (out_root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")

    print(f"Wrote {written} modules; skipped {skipped} (rejected by wabt)")
    print(f"  WAT: {wat_dir}")
    print(f"  WASM: {wasm_dir}")
    print(f"  Manifest: {out_root}/manifest.json")


if __name__ == "__main__":
    main()
