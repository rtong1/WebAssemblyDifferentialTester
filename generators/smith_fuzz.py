#!/usr/bin/env python3
"""Generate wasm-smith modules."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def smith_generate(seed_bytes: bytes, out_path: Path, max_funcs: int = 4) -> bool:
    """Run wasm-smith on the given seed bytes."""
    cmd = [
        "wasm-tools", "smith",
        "--max-funcs", str(max_funcs),
        "--max-instructions", "100",
        "--max-memory32-bytes", "65536",
        "--memory64-enabled", "false",
        "--threads-enabled", "false",
        "--gc-enabled", "false",
        "--shared-everything-threads-enabled", "false",
        "--exceptions-enabled", "false",
        "--tail-call-enabled", "false",
        "-o", str(out_path),
    ]
    try:
        r = subprocess.run(cmd, input=seed_bytes, capture_output=True, timeout=10)
        return r.returncode == 0 and out_path.exists() and out_path.stat().st_size > 0
    except subprocess.TimeoutExpired:
        return False


def has_named_export(wasm_path: str) -> str:
    """Return the first function export."""
    try:
        r = subprocess.run(
            ["wasm-objdump", "-x", wasm_path],
            capture_output=True,
            text=True,
            timeout=5,
        )
        for line in r.stdout.splitlines():
            line = line.strip()
            if not line.startswith("- func["):
                continue
            if " -> \"" in line:
                start = line.rfind(" -> \"")
                end = line.find("\"", start + 5)
                if start >= 0 and end > 0:
                    name = line[start + 5:end]
                    if name and name != "memory":
                        return name
    except Exception:
        pass
    return ""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="corpus/fuzz/wasm_smith")
    ap.add_argument("--count", type=int, default=200)
    ap.add_argument("--seed-base", type=int, default=1)
    args = ap.parse_args()

    out_root = PROJECT_ROOT / args.out_dir
    wasm_dir = out_root / "wasm"
    no_entry_dir = out_root / "no_entry_wasm"
    wasm_dir.mkdir(parents=True, exist_ok=True)
    no_entry_dir.mkdir(parents=True, exist_ok=True)

    for p in wasm_dir.glob("*.wasm"):
        p.unlink()
    for p in no_entry_dir.glob("*.wasm"):
        p.unlink()

    manifest = {}
    active = 0
    no_entry = 0
    skipped = 0

    for i in range(args.count):
        seed_int = args.seed_base + i
        seed_bytes = hashlib.sha256(str(seed_int).encode()).digest() * 4
        seed_hex = hashlib.sha256(seed_bytes).hexdigest()[:12]

        wasm_path = wasm_dir / f"smith_{seed_int:05d}_{seed_hex}.wasm"
        if not smith_generate(seed_bytes, wasm_path):
            skipped += 1
            continue

        export = has_named_export(str(wasm_path))
        if not export:
            wasm_path.replace(no_entry_dir / wasm_path.name)
            no_entry += 1
            continue

        rel = str(wasm_path.relative_to(PROJECT_ROOT)).replace("\\", "/")
        manifest[rel] = {"export": export, "args": []}
        active += 1

    (out_root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")

    print(f"wasm-smith: active {active}; no-entry {no_entry}; skipped {skipped}")
    print(f"  Active WASM: {wasm_dir}")
    print(f"  No-entry WASM: {no_entry_dir}")
    print(f"  Manifest: {out_root}/manifest.json (entries: {len(manifest)})")


if __name__ == "__main__":
    main()
