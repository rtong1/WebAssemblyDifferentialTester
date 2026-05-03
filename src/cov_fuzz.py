#!/usr/bin/env python3
"""Coverage-guided fuzzing helper."""
import argparse
import json
import math
import random
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Optional, Tuple

import wasmtime

sys.path.insert(0, str(Path(__file__).parent.parent))
from generators.mutate_wasm import mutate_bytes as _mutate_bytes_raw
from generators.section_mutate import MUTATIONS
from generators.wasm_sections import parse_sections, emit_sections


WASM_MAGIC  = b"\x00asm\x01\x00\x00\x00"
FUEL_BUDGET = 2_000_000
MAX_CORPUS  = 500


MANIFESTS = [
    "corpus/public/examples/manifest.json",
    "corpus/generated/section_mutation/manifest.json",
    "corpus/targeted/numeric_edge_cases/manifest.json",
    "corpus/replay/known_bugs/manifest.json",
]


SEED_DIRS = [
    "corpus/seeds/basic/wasm",
    "corpus/generated/compiler/wasm",
    "corpus/targeted/feature_smoke/wasm",
]


def _make_engine() -> wasmtime.Engine:
    cfg = wasmtime.Config()
    cfg.consume_fuel = True
    return wasmtime.Engine(cfg)

_ENGINE = _make_engine()


Seed = Tuple[bytes, Optional[str], list]



class FuelResult:
    __slots__ = ("valid", "fuel_consumed", "trapped", "error_msg")

    def __init__(self, valid: bool, fuel_consumed: int,
                 trapped: bool = False, error_msg: str = ""):
        self.valid         = valid
        self.fuel_consumed = fuel_consumed
        self.trapped       = trapped
        self.error_msg     = error_msg


def measure_fuel(wasm_bytes: bytes,
                 export: Optional[str] = None,
                 args: Optional[list] = None) -> FuelResult:
    if not wasm_bytes.startswith(WASM_MAGIC):
        return FuelResult(False, 0, error_msg="bad_magic")
    try:
        store = wasmtime.Store(_ENGINE)
        store.set_fuel(FUEL_BUDGET)
        module = wasmtime.Module(_ENGINE, wasm_bytes)
        wasmtime.Instance(store, module, [])
        fuel_inst = store.get_fuel()

        if export:
            store2 = wasmtime.Store(_ENGINE)
            store2.set_fuel(FUEL_BUDGET)
            inst2 = wasmtime.Instance(store2, module, [])
            fn = inst2.exports(store2).get(export)
            if fn is None:
                return FuelResult(True, FUEL_BUDGET - fuel_inst,
                                  error_msg="missing_export")
            try:
                fn(store2, *(args or []))
            except wasmtime.Trap:
                return FuelResult(True, FUEL_BUDGET - store2.get_fuel(),
                                  trapped=True)
            return FuelResult(True, FUEL_BUDGET - store2.get_fuel())

        return FuelResult(True, FUEL_BUDGET - fuel_inst)

    except wasmtime.WasmtimeError as e:
        return FuelResult(False, 0, error_msg=str(e)[:80])



class CoverageTracker:
    """Track fuel buckets."""
    def __init__(self) -> None:
        self.seen: set = set()

    def is_interesting(self, result: FuelResult) -> bool:
        outcome  = (result.valid, result.trapped, result.error_msg[:8])
        fuel_bin = int(math.log2(result.fuel_consumed + 1))
        key      = (outcome, fuel_bin)
        if key not in self.seen:
            self.seen.add(key)
            return True
        return False

    @property
    def n_features(self) -> int:
        return len(self.seen)



def _byte_mutate(data: bytes, aggressive: bool = False) -> bytes:
    flips  = random.randint(3, 15) if aggressive else random.randint(1, 5)
    result, _, _ = _mutate_bytes_raw(
        bytearray(data),
        flips=flips,
        skip_prefix=8,
        tail_fraction=0.8 if aggressive else 0.5,
    )
    return bytes(result)


def _section_mutate(data: bytes) -> Optional[bytes]:
    try:
        sections = parse_sections(data)
    except Exception:
        return None
    if not sections:
        return None
    _, mutate_fn = random.choice(MUTATIONS)
    result = mutate_fn(sections)
    if result is None:
        return None
    return emit_sections(result)


def _pick_mutation(data: bytes) -> bytes:
    r = random.random()
    if r < 0.50:
        return _byte_mutate(data, aggressive=False)
    elif r < 0.80:
        return _byte_mutate(data, aggressive=True)
    else:
        candidate = _section_mutate(data)
        return candidate if candidate is not None else _byte_mutate(data)



def load_seeds() -> list:
    """Return list of Seed tuples: (wasm_bytes, export_or_None, args)."""
    seeds: list = []


    for mpath in MANIFESTS:
        mp = Path(mpath)
        if not mp.exists():
            continue
        manifest = json.loads(mp.read_text(encoding="utf-8"))
        for wasm_path, entry in manifest.items():
            p = Path(wasm_path)
            if not p.exists():
                continue
            if isinstance(entry, dict):
                export = entry.get("export")
                args   = entry.get("args", [])
            elif isinstance(entry, str):
                export = entry
                args   = []
            else:
                export = None
                args   = []
            seeds.append((p.read_bytes(), export, args))


    for d in SEED_DIRS:
        p = Path(d)
        if p.is_dir():
            for f in sorted(p.glob("*.wasm")):
                seeds.append((f.read_bytes(), None, []))

    return seeds



def fuzz(n_iters: int, out_dir: Path, timeout_s: float) -> dict:
    out_wasm = out_dir / "wasm"
    out_wasm.mkdir(parents=True, exist_ok=True)

    tracker = CoverageTracker()

    corpus: list = []
    saved   = 0
    start_t = time.monotonic()
    stats   = defaultdict(int)


    print("Loading seeds...")
    raw_seeds = load_seeds()
    if not raw_seeds:
        raise SystemExit("No seed .wasm files found.")
    print(f"  {len(raw_seeds)} seed files")

    for wasm_bytes, export, args in raw_seeds:
        res = measure_fuel(wasm_bytes, export, args)
        if tracker.is_interesting(res):
            corpus.append((wasm_bytes, export, args))

    print(f"  {len(corpus)} interesting seeds (unique coverage features)")
    print(f"  Coverage features after seed phase: {tracker.n_features}")
    print()


    iter_i = 0
    while iter_i < n_iters:
        elapsed = time.monotonic() - start_t
        if elapsed >= timeout_s:
            print(f"\n[timeout] {elapsed:.1f}s elapsed, stopping.")
            break

        iter_i += 1
        if iter_i % 200 == 0:
            pct = iter_i / n_iters * 100
            print(f"  iter {iter_i:>6}/{n_iters}  corpus={len(corpus)}  "
                  f"saved={saved}  features={tracker.n_features}  "
                  f"elapsed={elapsed:.0f}s  ({pct:.0f}%)")


        parent_bytes, export, args = corpus[
            random.randint(max(0, len(corpus) - 50), len(corpus) - 1)
        ]
        mutant = _pick_mutation(parent_bytes)
        if len(mutant) < 8:
            stats["too_short"] += 1
            continue

        res = measure_fuel(mutant, export, args)
        stats["total"] += 1

        if tracker.is_interesting(res):
            stats["interesting"] += 1
            if len(corpus) < MAX_CORPUS:
                corpus.append((mutant, export, args))

            fname = f"cov_{saved:05d}.wasm"
            fpath = out_wasm / fname
            fpath.write_bytes(mutant)
            saved += 1

    return {
        "iterations": iter_i,
        "saved": saved,
        "corpus_size": len(corpus),
        "coverage_features": tracker.n_features,
        "stats": dict(stats),
    }



def main() -> None:
    ap = argparse.ArgumentParser(description="Coverage-guided wasm fuzzer")
    ap.add_argument("--iters",   type=int,   default=5_000,
                    help="Mutation iterations (default: 5000)")
    ap.add_argument("--out",     default="corpus/fuzz/coverage_guided",
                    help="Output directory (default: corpus/fuzz/coverage_guided)")
    ap.add_argument("--timeout", type=float, default=300.0,
                    help="Wall-clock timeout in seconds (default: 300)")
    args = ap.parse_args()

    out_dir = Path(args.out)
    print("=" * 56)
    print("Coverage-guided fuzzing")
    print("=" * 56)
    print(f"  Iterations : {args.iters}")
    print(f"  Timeout    : {args.timeout}s")
    print(f"  Output     : {out_dir}")
    print()

    summary = fuzz(args.iters, out_dir, args.timeout)


    manifest_path = out_dir / "manifest.json"
    manifest = {
        str(p).replace("\\", "/"): None
        for p in sorted((out_dir / "wasm").glob("*.wasm"))
    }
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    print()
    print("=" * 56)
    print(f"  Done.")
    print(f"  Iterations run   : {summary['iterations']}")
    print(f"  Interesting files: {summary['saved']}")
    print(f"  Corpus size      : {summary['corpus_size']}")
    print(f"  Coverage features: {summary['coverage_features']}")
    print(f"  Manifest         : {manifest_path}")
    print("=" * 56)


if __name__ == "__main__":
    main()
