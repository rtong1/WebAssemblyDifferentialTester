#!/usr/bin/env python3
import argparse
import json
import shutil
import sys
import tempfile
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.run_batch import (
    run_wasmtime,
    run_wasmer,
    run_chrome_record,
    run_firefox_record,
    load_manifest_map,
    choose_entrypoint,
)
from src.analyze_campaign import normalized_signature, equivalent_stdout, equivalent_function_return


WASM_HEADER = b"\x00asm\x01\x00\x00\x00"


def _signature(rec) -> tuple:
    if rec is None:
        return ("missing",)
    return normalized_signature(asdict(rec))


def collect_signatures(wasm_path: str, manifest: dict, timeout_s: int = 5) -> dict:
    """Run runtimes and collect comparison signatures."""
    recs = {
        "wasmtime": run_wasmtime(wasm_path, timeout_s, manifest),
        "wasmer":   run_wasmer(wasm_path, timeout_s, manifest),
    }
    chrome_rec = run_chrome_record(wasm_path, timeout_s, manifest)
    if chrome_rec is not None:
        recs["chrome"] = chrome_rec
    firefox_rec = run_firefox_record(wasm_path, timeout_s, manifest)
    if firefox_rec is not None:
        recs["firefox"] = firefox_rec

    out = {}
    for name, r in recs.items():
        d = asdict(r)
        out[name] = (normalized_signature(d), d.get("stdout", ""), d.get("function_return"))
    return out


def _pairs_differ(sigs: dict) -> bool:
    names = sorted(sigs.keys())
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            sig_a, out_a, ret_a = sigs[names[i]]
            sig_b, out_b, ret_b = sigs[names[j]]
            if sig_a != sig_b:
                return True
            if sig_a[0] == "ok":
                if not equivalent_stdout(out_a, out_b):
                    return True
                if not equivalent_function_return(ret_a, ret_b):
                    return True
    return False


def is_mismatch(wasm_path: str, manifest: dict, timeout_s: int = 5) -> bool:
    return _pairs_differ(collect_signatures(wasm_path, manifest, timeout_s))


def same_mismatch_shape(orig_sigs: dict, new_sigs: dict) -> bool:
    """Check that the same runtimes still disagree."""
    if set(orig_sigs.keys()) != set(new_sigs.keys()):
        return False
    for runtime in orig_sigs:
        if orig_sigs[runtime][0] != new_sigs[runtime][0]:
            return False
    return True


def minimize(wasm_bytes: bytes, base_manifest: dict, entry_info: dict, original_sigs: dict) -> bytes:
    if not wasm_bytes.startswith(WASM_HEADER):
        raise ValueError("input is not a WebAssembly binary")

    header = wasm_bytes[:len(WASM_HEADER)]
    body = bytearray(wasm_bytes[len(WASM_HEADER):])
    best = wasm_bytes

    chunk_size = max(len(body) // 4, 1)

    print(f"  Original size: {len(best)} bytes (body: {len(body)} bytes)")

    while chunk_size >= 1:
        improved = True
        while improved:
            improved = False
            i = 0
            while i < len(body):
                candidate_body = body[:i] + body[i + chunk_size:]
                candidate = header + bytes(candidate_body)

                with tempfile.NamedTemporaryFile(suffix=".wasm", delete=False) as tmp:
                    tmp_path = tmp.name
                    tmp.write(candidate)

                try:
                    tmp_manifest = dict(base_manifest)
                    tmp_manifest[tmp_path.replace("\\", "/")] = {
                        "export": entry_info["export"],
                        "args": entry_info.get("args", []),
                    }
                    cand_sigs = collect_signatures(tmp_path, tmp_manifest)
                    if _pairs_differ(cand_sigs) and same_mismatch_shape(original_sigs, cand_sigs):
                        body = candidate_body
                        best = candidate
                        improved = True
                        print(f"    Reduced to {len(best)} bytes (removed {chunk_size}B at offset {i})")
                    else:
                        i += chunk_size
                finally:
                    Path(tmp_path).unlink(missing_ok=True)

        chunk_size //= 2

    print(f"  Minimized size: {len(best)} bytes")
    return best


def write_repro_pack(test_id: str, original_path: str, minimal_bytes: bytes, by_runtime: dict) -> Path:
    repro_dir = Path("repros") / test_id[:16]
    repro_dir.mkdir(parents=True, exist_ok=True)

    (repro_dir / "minimal.wasm").write_bytes(minimal_bytes)

    original = Path(original_path)
    if original.exists():
        shutil.copy2(original, repro_dir / "original.wasm")

    lines = [
        f"# Repro: {test_id[:16]}",
        "",
        "## How to reproduce",
        "",
        "```bash",
        "wasmtime run minimal.wasm",
        "wasmer run minimal.wasm",
        "# browser runtimes via runners/chrome_runner.py and runners/firefox_runner.py",
        "```",
        "",
        "## Expected vs Observed",
        "",
        "| Runtime  | Status | stdout | stderr (truncated) |",
        "|----------|--------|--------|--------------------|",
    ]
    for rt in ("wasmtime", "wasmer", "chrome", "firefox"):
        r = by_runtime.get(rt, {})
        lines.append(
            f"| {rt:<8} | {r.get('status','-')} | `{r.get('stdout','')}` | `{(r.get('stderr','') or '')[:80]}` |"
        )

    lines += [
        "",
        "## Files",
        "",
        f"- Original: `{original_path}`  ({original.stat().st_size if original.exists() else '?'} bytes)",
        f"- Minimal:  `minimal.wasm`  ({len(minimal_bytes)} bytes)",
        f"- test_id: `{test_id}`",
    ]

    (repro_dir / "repro.md").write_text("\n".join(lines), encoding="utf-8")
    return repro_dir


def minimize_one(wasm_path: str, test_id: str, by_runtime: dict, manifest: dict = None) -> None:
    path = Path(wasm_path)
    if not path.exists():
        print(f"  [skip] file not found: {wasm_path}")
        return

    if manifest is None:
        manifest = load_manifest_map()

    print(f"\nMinimizing: {wasm_path}")

    if not is_mismatch(wasm_path, manifest):
        print("  [skip] no longer a mismatch")
        return

    entry_info = choose_entrypoint(wasm_path, manifest)
    if entry_info is None:
        print("  [skip] cannot determine entry point")
        return

    original_sigs = collect_signatures(wasm_path, manifest)
    minimal = minimize(path.read_bytes(), manifest, entry_info, original_sigs)
    repro_dir = write_repro_pack(test_id, wasm_path, minimal, by_runtime)
    print(f"  Repro pack saved to: {repro_dir}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--wasm", help="Minimize a single wasm file directly")
    parser.add_argument("--mismatches", default="results/mismatches.json")
    args = parser.parse_args()

    manifest = load_manifest_map()

    if args.wasm:
        minimize_one(wasm_path=args.wasm, test_id=Path(args.wasm).stem, by_runtime={}, manifest=manifest)
        return

    mismatches_path = Path(args.mismatches)
    if not mismatches_path.exists():
        raise SystemExit(f"Missing {mismatches_path}. Run analyze_campaign.py first.")

    mismatches = json.loads(mismatches_path.read_text(encoding="utf-8"))
    if not mismatches:
        print("No mismatches to minimize.")
        return

    print(f"Found {len(mismatches)} mismatch(es).")
    for m in mismatches:
        minimize_one(
            wasm_path=m.get("wasm_path", ""),
            test_id=m.get("test_id", "unknown"),
            by_runtime=m.get("by_runtime", {}),
            manifest=manifest,
        )


if __name__ == "__main__":
    main()
