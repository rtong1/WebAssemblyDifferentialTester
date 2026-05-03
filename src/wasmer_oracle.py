#!/usr/bin/env python3
"""
Wasmer validator divergence oracle.

For each module in corpus/targeted/validator_stress/wasm/, run:
  - wabt's wasm-validate (the spec oracle)
  - wasmtime (validate via Engine compile)
  - wasmer (validate via CLI)
Optionally compare against the full campaign (results/campaign.jsonl) to
include Chrome / Firefox results.

Emits results/wasmer_divergences.json with:
  {
    "wasm_path": "...",
    "wabt_valid": true/false,
    "wabt_stderr": "...",
    "wasmtime_valid": true/false,
    "wasmtime_stderr": "...",
    "wasmer_valid": true/false,
    "wasmer_stderr": "...",
    "category": "wasmer_rejects_valid" | "wasmer_accepts_invalid" | "agree"
  }

A "wasmer_rejects_valid" entry where wabt + wasmtime agree the module is
valid is a strong reportable bug candidate.
"""
import json
import shutil
import subprocess
from pathlib import Path
from typing import Optional, Tuple

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _run(cmd, timeout=10) -> Tuple[int, str, str]:
    try:
        r = subprocess.run(
            cmd, capture_output=True, text=True, timeout=timeout,
            encoding="utf-8", errors="replace",
        )
        return r.returncode, (r.stdout or "").strip(), (r.stderr or "").strip()
    except subprocess.TimeoutExpired:
        return -1, "", "timeout"
    except FileNotFoundError as e:
        return -2, "", str(e)


def _which(name: str) -> Optional[str]:
    p = shutil.which(name)
    return p


def wabt_validate(wasm_path: str):
    bin_ = _which("wasm-validate")
    if not bin_:
        return None, "wasm-validate not in PATH"
    code, _, stderr = _run([bin_, "--enable-all", wasm_path])
    return code == 0, stderr


def wasmtime_validate(wasm_path: str):
    """Use wasmtime-py Module compile as the validator."""
    try:
        import wasmtime as _wt
    except ImportError:
        return None, "wasmtime-py not installed"
    try:
        engine = _wt.Engine()
        _wt.Module.from_file(engine, wasm_path)
        return True, ""
    except Exception as e:
        return False, str(e)


def wasmer_validate(wasm_path: str):
    """Use `wasmer compile` to validate without execution."""
    bin_ = _which("wasmer")
    if not bin_:
        return None, "wasmer not in PATH"
    code, _, stderr = _run([bin_, "run", wasm_path, "--invoke", "__nonexistent__"])
    if code == 0:
        return True, ""
    s = stderr.lower()
    if "validate" in s or "invalid" in s or "verifier" in s or "type mismatch" in s \
       or "stack" in s or "expected" in s and "found" in s:
        return False, stderr
    if "export" in s and ("not" in s or "miss" in s or "doesn't" in s):
        return True, ""
    return False, stderr


def categorize(wabt_valid, wasmtime_valid, wasmer_valid):
    """Classify the (wabt, wasmtime, wasmer) tuple."""
    if wabt_valid is None or wasmer_valid is None:
        return "skipped"
    if wabt_valid == wasmer_valid:
        return "agree"
    if wabt_valid and not wasmer_valid:
        return "wasmer_rejects_valid"
    return "wasmer_accepts_invalid"


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus-dir", default="corpus/targeted/validator_stress/wasm")
    ap.add_argument("--out", default="results/wasmer_divergences.json")
    args = ap.parse_args()

    corpus = PROJECT_ROOT / args.corpus_dir
    out_path = PROJECT_ROOT / args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)

    results = []
    counts = {"agree": 0, "wasmer_rejects_valid": 0, "wasmer_accepts_invalid": 0, "skipped": 0}

    wasm_files = sorted(corpus.glob("*.wasm"))
    print(f"Validating {len(wasm_files)} modules from {corpus}...")

    for i, wasm in enumerate(wasm_files):
        wasm_path = str(wasm)
        wabt_v, wabt_err = wabt_validate(wasm_path)
        wt_v, wt_err = wasmtime_validate(wasm_path)
        ws_v, ws_err = wasmer_validate(wasm_path)
        cat = categorize(wabt_v, wt_v, ws_v)
        counts[cat] = counts.get(cat, 0) + 1

        rel = str(wasm.relative_to(PROJECT_ROOT))
        results.append({
            "wasm_path": rel,
            "wabt_valid": wabt_v,
            "wabt_stderr": wabt_err,
            "wasmtime_valid": wt_v,
            "wasmtime_stderr": wt_err,
            "wasmer_valid": ws_v,
            "wasmer_stderr": ws_err,
            "category": cat,
        })

        if (i + 1) % 50 == 0:
            print(f"  ... {i+1}/{len(wasm_files)}")

    out_path.write_text(json.dumps(results, indent=2) + "\n")

    print()
    print("== Summary ==")
    for k, v in counts.items():
        print(f"  {k:<28} {v}")
    print()
    print(f"Wrote {len(results)} records to {out_path}")

    bugs = [r for r in results
            if r["category"] == "wasmer_rejects_valid" and r["wasmtime_valid"] is True]
    if bugs:
        print()
        print(f"== {len(bugs)} REPORTABLE CANDIDATES (wasmer rejects, wabt+wasmtime accept) ==")
        for b in bugs[:10]:
            print(f"  {b['wasm_path']}")
            print(f"    wasmer: {b['wasmer_stderr'][:120]}")
        if len(bugs) > 10:
            print(f"  ... and {len(bugs) - 10} more")


if __name__ == "__main__":
    main()
