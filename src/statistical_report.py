
"""Build campaign statistics."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Any

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.analyze_campaign import (
    validation_error_category,
    trap_category,
    runtime_error_category,
)

CAMPAIGN_PATH  = Path("results/campaign.jsonl")
MISMATCH_PATH  = Path("results/mismatches.json")
REPORT_PATH    = Path("results/statistical_report.md")
STATS_JSON     = Path("results/stats.json")

CORPUS_TAGS = [
    ("corpus/seeds/basic",                         "Seed corpus"),
    ("corpus/generated/byte_mutation/safe",        "Byte mutation (safe)"),
    ("corpus/generated/byte_mutation/aggressive",  "Byte mutation (aggressive)"),
    ("corpus/generated/compiler",                  "Compiler-generated"),
    ("corpus/public/examples",                     "Public examples"),
    ("corpus/generated/wat_mutation",              "WAT-level mutation"),
    ("corpus/generated/section_mutation",          "Section-aware mutation"),
    ("corpus/targeted/feature_smoke",              "Feature smoke tests"),
    ("corpus/targeted/numeric_edge_cases",         "Numeric edge cases"),
    ("corpus/replay/known_bugs",                   "Known-bug replay"),
    ("corpus/targeted/validator_stress",           "Validator stress"),
    ("corpus/targeted/boundary_sweep",             "Boundary sweep"),
    ("corpus/fuzz/wasm_smith",                     "wasm-smith fuzz"),
]

RUNTIMES = ["wasmtime", "wasmer", "chrome", "firefox"]


def corpus_tag(path: str) -> str:
    path = path.replace("\\", "/")
    for tag, _ in CORPUS_TAGS:
        if tag in path:
            return tag
    return "other"


def pct(n: int, d: int) -> str:
    if d == 0:
        return "n/a"
    return f"{100 * n / d:.1f}%"


def median(vals: List[float]) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    m = len(s) // 2
    return s[m] if len(s) % 2 else (s[m - 1] + s[m]) / 2


def build_report(rows: List[Dict], mismatches: List[Dict]) -> tuple:
    """Return (markdown_str, stats_dict)."""

    runtimes_present = sorted(set(r["runtime"] for r in rows))
    all_wasm = sorted(set(r["wasm_path"] for r in rows))
    n_files = len(all_wasm)
    n_records = len(rows)


    status_by_rt: Dict[str, Counter] = defaultdict(Counter)
    for r in rows:
        status_by_rt[r["runtime"]][r["status"]] += 1


    valcat_by_rt: Dict[str, Counter] = defaultdict(Counter)
    for r in rows:
        if r["status"] == "validation_error":
            valcat_by_rt[r["runtime"]][
                validation_error_category(r.get("stderr", ""))
            ] += 1


    trapcat_by_rt: Dict[str, Counter] = defaultdict(Counter)
    for r in rows:
        if r["status"] == "trap":
            trapcat_by_rt[r["runtime"]][
                trap_category(r.get("stderr", ""))
            ] += 1


    corpus_counts: Counter = Counter()
    corpus_ok: Counter = Counter()
    corpus_trap: Counter = Counter()
    corpus_valerr: Counter = Counter()
    corpus_error: Counter = Counter()
    for r in rows:
        if r["runtime"] != "wasmtime":
            continue
        tag = corpus_tag(r["wasm_path"])
        corpus_counts[tag] += 1
        if r["status"] == "ok":
            corpus_ok[tag] += 1
        elif r["status"] == "trap":
            corpus_trap[tag] += 1
        elif r["status"] == "validation_error":
            corpus_valerr[tag] += 1
        else:
            corpus_error[tag] += 1


    dur_by_rt: Dict[str, List[int]] = defaultdict(list)
    for r in rows:
        dur_by_rt[r["runtime"]].append(r["duration_ms"])

    timing = {}
    for rt in runtimes_present:
        vals = dur_by_rt[rt]
        timing[rt] = {
            "mean_ms":   int(sum(vals) / len(vals)) if vals else 0,
            "median_ms": int(median(vals)),
            "total_s":   round(sum(vals) / 1000, 1),
            "max_ms":    max(vals) if vals else 0,
        }



    by_test: Dict[str, Dict[str, str]] = defaultdict(dict)
    for r in rows:
        by_test[r["test_id"]][r["runtime"]] = r["status"]

    n_comparable = 0
    n_agree_all = 0
    n_partial_agree = 0
    for test_id, rt_status in by_test.items():
        statuses = [rt_status[rt] for rt in runtimes_present if rt in rt_status]
        if len(statuses) < 2:
            continue
        n_comparable += 1
        if len(set(statuses)) == 1:
            n_agree_all += 1
        else:
            n_partial_agree += 1

    n_mismatches = len(mismatches)
    n_critical   = sum(1 for m in mismatches if m.get("severity") == "critical")


    stats = {
        "total_wasm_files": n_files,
        "total_records": n_records,
        "runtimes": runtimes_present,
        "n_comparable_tests": n_comparable,
        "n_mismatches": n_mismatches,
        "n_critical_mismatches": n_critical,
        "agreement_rate": round(n_agree_all / n_comparable, 4) if n_comparable else 0,
        "status_by_runtime": {rt: dict(status_by_rt[rt]) for rt in runtimes_present},
        "validation_error_categories": {rt: dict(valcat_by_rt[rt]) for rt in runtimes_present},
        "trap_categories": {rt: dict(trapcat_by_rt[rt]) for rt in runtimes_present},
        "corpus_breakdown": {
            tag: {
                "total":    corpus_counts[tag],
                "ok":       corpus_ok[tag],
                "trap":     corpus_trap[tag],
                "val_err":  corpus_valerr[tag],
                "error":    corpus_error[tag],
            }
            for tag, _ in CORPUS_TAGS if corpus_counts[tag] > 0
        },
        "timing_ms": timing,
    }


    lines = []
    A = lines.append

    A("# Differential Testing - Statistical Report")
    A("")
    A("## 1. Campaign Overview")
    A("")
    A(f"| Metric | Value |")
    A(f"|--------|-------|")
    A(f"| Wasm modules tested | **{n_files}** |")
    A(f"| Total runtime invocations | **{n_records}** |")
    A(f"| Runtimes | {', '.join(runtimes_present)} |")
    A(f"| Comparable test pairs | **{n_comparable}** |")
    A(f"| Mismatches detected | **{n_mismatches}** |")
    A(f"| Critical mismatches (crash) | **{n_critical}** |")
    A(f"| Cross-runtime agreement rate | **{pct(n_agree_all, n_comparable)}** |")
    A("")

    A("## 2. Status Distribution by Runtime")
    A("")
    all_statuses = sorted({s for rt in runtimes_present for s in status_by_rt[rt]})
    header = "| Status | " + " | ".join(runtimes_present) + " |"
    sep    = "|--------|" + "|".join(["--------"] * len(runtimes_present)) + "|"
    A(header)
    A(sep)
    for st in all_statuses:
        row = f"| {st} | " + " | ".join(
            str(status_by_rt[rt].get(st, 0)) for rt in runtimes_present
        ) + " |"
        A(row)
    A("")

    A("## 3. Corpus Coverage")
    A("")
    A("| Corpus | Files | ok | trap | validation_error | error | ok% |")
    A("|--------|-------|----|------|------------------|-------|-----|")
    for tag, label in CORPUS_TAGS:
        if corpus_counts[tag] == 0:
            continue
        total = corpus_counts[tag]
        ok    = corpus_ok[tag]
        trap  = corpus_trap[tag]
        ve    = corpus_valerr[tag]
        err   = corpus_error[tag]
        A(f"| {label} | {total} | {ok} | {trap} | {ve} | {err} | {pct(ok, total)} |")
    A("")

    A("## 4. Validation Error Subcategories (wasmtime)")
    A("")
    wt_vcats = valcat_by_rt["wasmtime"]
    total_ve = sum(wt_vcats.values())
    A(f"Total validation errors: {total_ve}")
    A("")
    A("| Category | Count | % |")
    A("|----------|-------|---|")
    for cat, cnt in sorted(wt_vcats.items(), key=lambda x: -x[1]):
        A(f"| {cat} | {cnt} | {pct(cnt, total_ve)} |")
    A("")

    A("## 5. Trap Subcategories")
    A("")
    A("| Category | " + " | ".join(runtimes_present) + " |")
    A("|----------|" + "|".join(["----------"] * len(runtimes_present)) + "|")
    all_trap_cats = sorted({c for rt in runtimes_present for c in trapcat_by_rt[rt]})
    for cat in all_trap_cats:
        row = f"| {cat} | " + " | ".join(
            str(trapcat_by_rt[rt].get(cat, 0)) for rt in runtimes_present
        ) + " |"
        A(row)
    A("")

    A("## 6. Runtime Performance")
    A("")
    A("| Runtime | Mean (ms) | Median (ms) | Max (ms) | Total (s) |")
    A("|---------|-----------|-------------|----------|-----------|")
    for rt in runtimes_present:
        t = timing[rt]
        A(f"| {rt} | {t['mean_ms']} | {t['median_ms']} | {t['max_ms']} | {t['total_s']} |")
    A("")

    A("## 7. Section Mutation vs Byte Mutation")
    A("")
    A("Demonstrates that section-aware mutation reaches different validator")
    A("code paths than byte-level mutation.")
    A("")
    A("| Mutation Strategy | Files | Top Error Category |")
    A("|-------------------|-------|--------------------|")
    for tag, label in [("section_mutated", "Section-aware"), ("mutated_safe", "Byte (safe)"),
                        ("mutated_aggressive", "Byte (aggressive)")]:
        cats: Counter = Counter()
        n = 0
        for r in rows:
            if tag not in r["wasm_path"] or r["runtime"] != "wasmtime": continue
            if r["status"] == "validation_error":
                cats[validation_error_category(r.get("stderr", ""))] += 1
            n += 1
        top = cats.most_common(1)[0][0] if cats else "n/a"
        A(f"| {label} | {n} | {top} |")
    A("")

    A("---")
    A("*Generated by `src/statistical_report.py`*")

    return "\n".join(lines) + "\n", stats


def main() -> None:
    if not CAMPAIGN_PATH.exists():
        raise SystemExit(f"Missing {CAMPAIGN_PATH}. Run src/run_batch.py first.")
    if not MISMATCH_PATH.exists():
        raise SystemExit(f"Missing {MISMATCH_PATH}. Run src/analyze_campaign.py first.")

    rows = [json.loads(l) for l in CAMPAIGN_PATH.open(encoding="utf-8") if l.strip()]
    mismatches = json.loads(MISMATCH_PATH.read_text(encoding="utf-8"))

    report_md, stats = build_report(rows, mismatches)

    REPORT_PATH.write_text(report_md, encoding="utf-8")
    STATS_JSON.write_text(json.dumps(stats, indent=2), encoding="utf-8")

    print(f"Wrote: {REPORT_PATH}")
    print(f"Wrote: {STATS_JSON}")
    print()

    print(f"  Modules tested:     {stats['total_wasm_files']}")
    print(f"  Total invocations:  {stats['total_records']}")
    print(f"  Agreement rate:     {stats['agreement_rate']*100:.1f}%")
    print(f"  Mismatches:         {stats['n_mismatches']}")
    print(f"  Critical:           {stats['n_critical_mismatches']}")


if __name__ == "__main__":
    main()
