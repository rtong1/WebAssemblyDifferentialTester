#!/usr/bin/env python3
import json
import re
import shutil
from collections import defaultdict, Counter
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Any, Tuple


DIGITS_ONLY = re.compile(r"^\s*-?\d+\s*$")

TRAP_CATS = [
    ("divide_by_zero", re.compile(r"divide by zero", re.IGNORECASE)),
    ("unreachable", re.compile(r"\bunreachable\b|wasm `unreachable`", re.IGNORECASE)),
    ("oob_memory", re.compile(r"out of bounds|memory fault", re.IGNORECASE)),
]

VALIDATION_CATS = [
    ("missing_export",  re.compile(r"Missing export", re.IGNORECASE)),
    ("not_a_function",  re.compile(r"is not a function", re.IGNORECASE)),
    ("not_a_function",  re.compile(r"type incompatibility", re.IGNORECASE)),
    ("not_a_function",  re.compile(r"doesn'?t export a function", re.IGNORECASE)),
    ("not_a_function",  re.compile(r"incompatible export type", re.IGNORECASE)),
    ("arity_mismatch",  re.compile(r"too (?:few|many) parameters", re.IGNORECASE)),
    ("arity_mismatch",  re.compile(r"argument .*required", re.IGNORECASE)),

    ("type_mismatch",   re.compile(r"type mismatch", re.IGNORECASE)),
    ("type_mismatch",   re.compile(r"expected (?:type )?\w+, found", re.IGNORECASE)),
    ("type_mismatch",   re.compile(r"not enough arguments on the stack", re.IGNORECASE)),

    ("section_mismatch", re.compile(r"function count.*code section", re.IGNORECASE)),
    ("section_mismatch", re.compile(r"section out of order", re.IGNORECASE)),
    ("section_mismatch", re.compile(r"function section.*non.zero count", re.IGNORECASE)),
    ("section_size_mismatch", re.compile(r"section size mismatch", re.IGNORECASE)),

    ("index_oob",       re.compile(r"no signature at index", re.IGNORECASE)),
    ("index_oob",       re.compile(r"(function|type|table|element) index.*out of bounds", re.IGNORECASE)),
    ("index_oob",       re.compile(r"exported function index out of bounds", re.IGNORECASE)),
    ("index_oob",       re.compile(r"type index out of bounds", re.IGNORECASE)),
    ("index_oob",       re.compile(r"(signature|function) index out of range", re.IGNORECASE)),
    ("index_oob",       re.compile(r'Validate\("unknown (type|function)\b', re.IGNORECASE)),

    ("truncated",       re.compile(r"fell off end", re.IGNORECASE)),
    ("truncated",       re.compile(r"end.of.file", re.IGNORECASE)),
    ("unexpected_end",  re.compile(r"unexpected end", re.IGNORECASE)),

    ("parse_failure",   re.compile(r"failed to parse|unknown binary version", re.IGNORECASE)),
    ("parse_failure",   re.compile(r"expected magic word|magic byte mismatch", re.IGNORECASE)),
    ("parse_failure",   re.compile(r"expected version", re.IGNORECASE)),
    ("parse_failure",   re.compile(r"Wasm decoding failed", re.IGNORECASE)),
    ("section_mismatch", re.compile(r'Validate\("(function|section)', re.IGNORECASE)),

    ("unknown_opcode",  re.compile(r"unknown (opcode|operator)", re.IGNORECASE)),

    ("trailing_bytes",  re.compile(r"trailing bytes", re.IGNORECASE)),
    ("malformed",       re.compile(r"\bmalformed\b", re.IGNORECASE)),
    ("unexpected",      re.compile(r"unexpected", re.IGNORECASE)),
    ("validation_failure", re.compile(r"validation", re.IGNORECASE)),
    ("invalid",         re.compile(r"\binvalid\b", re.IGNORECASE)),
    ("invalid",         re.compile(r"illegal opcode", re.IGNORECASE)),
    ("invalid",         re.compile(r"local index out of bounds", re.IGNORECASE)),
    ("invalid",         re.compile(r"unknown local", re.IGNORECASE)),
]

RUNTIME_ERROR_CATS = [
    ("internal_error", re.compile(r"internal error", re.IGNORECASE)),
    ("assert_failure", re.compile(r"assert", re.IGNORECASE)),
    ("segfault", re.compile(r"segmentation fault", re.IGNORECASE)),
    ("panic", re.compile(r"\bpanic\b", re.IGNORECASE)),
    ("abort", re.compile(r"\babort\b", re.IGNORECASE)),
]


def trap_category(stderr: str) -> str:
    s = (stderr or "").strip()
    if not s:
        return "unknown"
    for name, pat in TRAP_CATS:
        if pat.search(s):
            return name
    return "unknown"


def validation_error_category(stderr: str) -> str:
    s = (stderr or "").strip()
    if not s:
        return "unknown"
    for name, pat in VALIDATION_CATS:
        if pat.search(s):
            return name
    return "unknown"


def runtime_error_category(stderr: str) -> str:
    s = (stderr or "").strip()
    if not s:
        return "unknown"
    for name, pat in RUNTIME_ERROR_CATS:
        if pat.search(s):
            return name
    return "unknown"


def normalize_stdout(s: str) -> str:
    return (s or "").strip()


def equivalent_stdout(a: str, b: str) -> bool:
    """Compare program stdout."""
    return normalize_stdout(a) == normalize_stdout(b)


def equivalent_function_return(a, b) -> bool:
    """Compare canonical function return strings."""
    if a is None and b is None:
        return True
    if a is None or b is None:
        return False

    sa, sb = str(a).strip(), str(b).strip()

    a_is_bits = sa.startswith(("f32:0x", "f64:0x", "i64:0x"))
    b_is_bits = sb.startswith(("f32:0x", "f64:0x", "i64:0x"))

    if a_is_bits and b_is_bits:
        if sa == sb:
            return True
        try:
            import math
            da = _decode_bits_to_number(sa)
            db = _decode_bits_to_number(sb)
            if math.isnan(da) and math.isnan(db):
                return True
        except (ValueError, TypeError):
            pass
        return False

    if a_is_bits or b_is_bits:
        bits_str  = sa if a_is_bits else sb
        plain_str = sb if a_is_bits else sa
        try:
            decoded = _decode_bits_to_number(bits_str)
        except (ValueError, TypeError):
            return False
        import math
        plain_lower = plain_str.lower()
        if plain_lower in ("nan", "-nan", "+nan") and math.isnan(decoded):
            return True
        try:
            plain = float(plain_str)
        except (ValueError, TypeError):
            return False
        if math.isnan(decoded) and math.isnan(plain):
            return True
        if decoded == plain:
            return True
        if bits_str.startswith("i64:"):
            try:
                if decoded == int(plain_str):
                    return True
            except (ValueError, TypeError):
                pass
        avg = (abs(decoded) + abs(plain)) / 2
        if avg > 0 and abs(decoded - plain) / avg < 1.5e-7:
            return True
        return False

    if sa == sb:
        return True
    if sa.lower() in ("nan", "-nan", "+nan") and sb.lower() in ("nan", "-nan", "+nan"):
        return True
    try:
        import math
        fa, fb = float(sa), float(sb)
        if math.isnan(fa) and math.isnan(fb):
            return True
        if fa == fb:
            return True
        avg = (abs(fa) + abs(fb)) / 2
        if avg > 0 and abs(fa - fb) / avg < 1.5e-7:
            return True
    except (ValueError, TypeError, ZeroDivisionError):
        pass
    return False


def _decode_bits_to_number(bits_str: str) -> float:
    """Decode 'f32:0x...', 'f64:0x...', 'i64:0x...' to a Python number."""
    import struct
    kind, hexpart = bits_str.split(":0x", 1)
    raw = int(hexpart, 16)
    if kind == "f32":
        return struct.unpack(">f", struct.pack(">I", raw & 0xFFFFFFFF))[0]
    if kind == "f64":
        return struct.unpack(">d", struct.pack(">Q", raw & 0xFFFFFFFFFFFFFFFF))[0]
    if kind == "i64":
        v = raw & 0xFFFFFFFFFFFFFFFF
        return float(v - (1 << 64) if v >= (1 << 63) else v)
    raise ValueError(f"unknown bits kind: {kind}")


def load_jsonl(path: Path) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rows.append(json.loads(line))
    return rows


def normalized_signature(rec: Dict[str, Any]) -> Tuple:
    """Build a comparable runtime signature."""
    status = rec.get("status")

    if status == "trap":
        return ("trap", trap_category(rec.get("stderr", "")))

    if status == "validation_error":
        return ("validation_error",)

    if status == "runtime_error":
        return ("runtime_error", runtime_error_category(rec.get("stderr", "")))

    if status == "timeout":
        return ("timeout",)

    if status == "error":
        return ("error",)

    return ("ok",)


@dataclass
class Mismatch:
    test_id: str
    wasm_path: str
    reason: str
    by_runtime: Dict[str, Dict[str, Any]]
    severity: str = "normal"


def build_metrics_markdown(summary: Dict[str, Any]) -> str:
    lines: List[str] = []

    lines.append("# Differential Testing Metrics")
    lines.append("")

    lines.append("## Overall")
    lines.append(f"- Number of tests: {summary['num_tests']}")
    lines.append(f"- Number of runtime records: {summary['num_records']}")
    lines.append(f"- Number of mismatches: {summary['num_mismatches']}")
    lines.append(f"- Number of critical mismatches (crash): {summary.get('num_critical_mismatches', 0)}")
    lines.append("")

    lines.append("## Records per Runtime")
    for runtime, count in summary["records_per_runtime"].items():
        lines.append(f"- {runtime}: {count}")
    lines.append("")

    lines.append("## Status Counts by Runtime")
    for runtime, counts in summary["status_counts_by_runtime"].items():
        lines.append(f"### {runtime}")
        for status, count in counts.items():
            lines.append(f"- {status}: {count}")
        lines.append("")

    lines.append("## Trap Categories by Runtime")
    trap_categories = summary.get("trap_categories_by_runtime", {})
    if trap_categories:
        for runtime, counts in trap_categories.items():
            lines.append(f"### {runtime}")
            if counts:
                for category, count in counts.items():
                    lines.append(f"- {category}: {count}")
            else:
                lines.append("- none")
            lines.append("")
    else:
        lines.append("- none")
        lines.append("")

    lines.append("## Validation Error Categories by Runtime")
    validation_categories = summary.get("validation_error_categories_by_runtime", {})
    if validation_categories:
        for runtime, counts in validation_categories.items():
            lines.append(f"### {runtime}")
            if counts:
                for category, count in counts.items():
                    lines.append(f"- {category}: {count}")
            else:
                lines.append("- none")
            lines.append("")
    else:
        lines.append("- none")
        lines.append("")

    lines.append("## Runtime Error Categories by Runtime")
    runtime_categories = summary.get("runtime_error_categories_by_runtime", {})
    if runtime_categories:
        for runtime, counts in runtime_categories.items():
            lines.append(f"### {runtime}")
            if counts:
                for category, count in counts.items():
                    lines.append(f"- {category}: {count}")
            else:
                lines.append("- none")
            lines.append("")
    else:
        lines.append("- none")
        lines.append("")

    return "\n".join(lines).strip() + "\n"


def write_triage_artifacts(mismatches: List[Mismatch], triage_dir: Path) -> None:
    """Write per-mismatch triage files."""
    if triage_dir.exists():
        shutil.rmtree(triage_dir)
    triage_dir.mkdir(parents=True, exist_ok=True)

    for mismatch in mismatches:
        case_dir = triage_dir / mismatch.test_id
        case_dir.mkdir(parents=True, exist_ok=True)

        wasm_src = Path(mismatch.wasm_path)
        if wasm_src.exists():
            shutil.copy2(wasm_src, case_dir / "module.wasm")

        if "wasmtime" in mismatch.by_runtime:
            (case_dir / "wasmtime.json").write_text(
                json.dumps(mismatch.by_runtime["wasmtime"], indent=2),
                encoding="utf-8",
            )

        if "wasmer" in mismatch.by_runtime:
            (case_dir / "wasmer.json").write_text(
                json.dumps(mismatch.by_runtime["wasmer"], indent=2),
                encoding="utf-8",
            )

        if "firefox" in mismatch.by_runtime:
            (case_dir / "firefox.json").write_text(
                json.dumps(mismatch.by_runtime["firefox"], indent=2),
                encoding="utf-8",
            )

        notes = [
            f"test_id: {mismatch.test_id}",
            f"wasm_path: {mismatch.wasm_path}",
            f"reason: {mismatch.reason}",
            "",
            "Next steps:",
            "- Re-run the copied module manually on both runtimes",
            "- Inspect export names and function signatures",
            "- Determine whether this is a runtime bug, harness issue, or normalization issue",
        ]
        (case_dir / "notes.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")


def main() -> None:
    import argparse
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))

    parser = argparse.ArgumentParser(description="Analyze campaign results.")
    parser.add_argument(
        "--minimize",
        action="store_true",
        help="Run the minimizer for each mismatch.",
    )
    args = parser.parse_args()

    in_path = Path("results/campaign.jsonl")
    if not in_path.exists():
        raise SystemExit(f"Missing {in_path}. Run src/run_batch.py first.")

    rows = load_jsonl(in_path)

    groups: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for r in rows:
        groups[r["test_id"]].append(r)

    runtime_counts = Counter()
    status_counts_by_runtime = defaultdict(Counter)
    trap_categories_by_runtime = defaultdict(Counter)
    validation_error_categories_by_runtime = defaultdict(Counter)
    runtime_error_categories_by_runtime = defaultdict(Counter)

    mismatches: List[Mismatch] = []

    comparable_test_count = 0

    for test_id, recs in groups.items():
        by_rt = {r["runtime"]: r for r in recs}

        for r in recs:
            runtime = r["runtime"]
            status = r["status"]

            runtime_counts[runtime] += 1
            status_counts_by_runtime[runtime][status] += 1

            if status == "trap":
                cat = trap_category(r.get("stderr", ""))
                trap_categories_by_runtime[runtime][cat] += 1
            elif status == "validation_error":
                cat = validation_error_category(r.get("stderr", ""))
                validation_error_categories_by_runtime[runtime][cat] += 1
            elif status == "runtime_error":
                cat = runtime_error_category(r.get("stderr", ""))
                runtime_error_categories_by_runtime[runtime][cat] += 1

        runtimes = sorted(by_rt.keys())
        if len(runtimes) >= 2:
            comparable_test_count += 1

        diffs_for_test = []
        for i in range(len(runtimes)):
            for j in range(i + 1, len(runtimes)):
                rt_a, rt_b = runtimes[i], runtimes[j]
                a = by_rt[rt_a]
                b = by_rt[rt_b]

                sig_a = normalized_signature(a)
                sig_b = normalized_signature(b)

                stdout_eq = True
                fn_return_eq = True
                if sig_a[0] == "ok" and sig_b[0] == "ok":
                    stdout_eq = equivalent_stdout(a.get("stdout", ""), b.get("stdout", ""))
                    fn_return_eq = equivalent_function_return(
                        a.get("function_return"), b.get("function_return")
                    )

                sig_eq = (sig_a == sig_b)

                if not (sig_eq and stdout_eq and fn_return_eq):
                    if not sig_eq:
                        diffs_for_test.append(f"{rt_a}={sig_a} vs {rt_b}={sig_b}")
                    if not stdout_eq:
                        diffs_for_test.append(f"stdout {rt_a}={repr(a.get('stdout',''))} vs {rt_b}={repr(b.get('stdout',''))}")
                    if not fn_return_eq:
                        diffs_for_test.append(f"function_return {rt_a}={a.get('function_return')!r} vs {rt_b}={b.get('function_return')!r}")

        if diffs_for_test:
            any_rec = next(iter(by_rt.values()))
            has_crash = any(r.get("status") == "runtime_error" for r in by_rt.values())
            mismatches.append(
                Mismatch(
                    test_id=test_id,
                    wasm_path=any_rec.get("wasm_path"),
                    reason="Mismatch in: " + "; ".join(diffs_for_test),
                    by_runtime=by_rt,
                    severity="critical" if has_crash else "normal",
                )
            )

    out_summary = {
        "num_tests": comparable_test_count,
        "num_records": len(rows),
        "records_per_runtime": dict(runtime_counts),
        "status_counts_by_runtime": {
            rt: dict(cnt) for rt, cnt in status_counts_by_runtime.items()
        },
        "trap_categories_by_runtime": {
            rt: dict(cnt) for rt, cnt in trap_categories_by_runtime.items()
        },
        "validation_error_categories_by_runtime": {
            rt: dict(cnt) for rt, cnt in validation_error_categories_by_runtime.items()
        },
        "runtime_error_categories_by_runtime": {
            rt: dict(cnt) for rt, cnt in runtime_error_categories_by_runtime.items()
        },
        "num_mismatches": len(mismatches),
        "num_critical_mismatches": sum(1 for m in mismatches if m.severity == "critical"),
    }

    results_dir = Path("results")
    results_dir.mkdir(parents=True, exist_ok=True)

    (results_dir / "summary.json").write_text(
        json.dumps(out_summary, indent=2),
        encoding="utf-8",
    )
    (results_dir / "mismatches.json").write_text(
        json.dumps([asdict(m) for m in mismatches], indent=2),
        encoding="utf-8",
    )
    (results_dir / "metrics.md").write_text(
        build_metrics_markdown(out_summary),
        encoding="utf-8",
    )

    triage_dir = results_dir / "triage"
    if mismatches:
        write_triage_artifacts(mismatches, triage_dir)
        if args.minimize:
            from minimizer.minimize import minimize_one
            for m in mismatches:
                minimize_one(
                    wasm_path=m.wasm_path,
                    test_id=m.test_id,
                    by_runtime=m.by_runtime,
                )
    else:
        if triage_dir.exists():
            shutil.rmtree(triage_dir)

    print("Wrote: results/summary.json")
    print("Wrote: results/mismatches.json")
    print("Wrote: results/metrics.md")
    if mismatches:
        print(f"Wrote triage bundles to: {triage_dir}")
        if args.minimize:
            print(f"Wrote repro packs to: repros/")
    critical = [m for m in mismatches if m.severity == "critical"]
    print(f"Mismatches: {len(mismatches)} / {comparable_test_count}")
    if critical:
        print(f"[CRITICAL] {len(critical)} crash mismatch(es): runtime_error in at least one engine")
        for m in critical:
            print(f"  {m.wasm_path}: {m.reason[:100]}")


if __name__ == "__main__":
    main()
