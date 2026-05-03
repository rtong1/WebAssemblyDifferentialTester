#!/usr/bin/env python3
"""Generate section-level mutated modules."""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Callable, List, Optional

sys.path.insert(0, str(Path(__file__).parent.parent))
from generators.wasm_sections import (
    Section,
    SECTION_NAMES,
    parse_sections,
    emit_sections,
)



def drop_section(sections: List[Section], target_id: int) -> Optional[List[Section]]:
    """Drop matching sections."""
    out = [s for s in sections if s.id != target_id]
    if len(out) == len(sections):
        return None
    return out


def duplicate_section(sections: List[Section], target_id: int) -> Optional[List[Section]]:
    """Duplicate the first matching section."""
    out = []
    inserted = False
    for s in sections:
        out.append(s)
        if not inserted and s.id == target_id:
            out.append(Section(s.id, s.payload))
            inserted = True
    if not inserted:
        return None
    return out


def swap_adjacent_sections(sections: List[Section], a_id: int, b_id: int) -> Optional[List[Section]]:
    """Swap two section positions."""
    a_idx = next((i for i, s in enumerate(sections) if s.id == a_id), None)
    b_idx = next((i for i, s in enumerate(sections) if s.id == b_id), None)
    if a_idx is None or b_idx is None or a_idx == b_idx:
        return None
    out = list(sections)
    out[a_idx], out[b_idx] = out[b_idx], out[a_idx]
    return out


def truncate_section_payload(sections: List[Section], target_id: int, drop_bytes: int = 1) -> Optional[List[Section]]:
    """Trim bytes from one section payload."""
    out = []
    touched = False
    for s in sections:
        if s.id == target_id and len(s.payload) > drop_bytes and not touched:
            out.append(Section(s.id, s.payload[:-drop_bytes]))
            touched = True
        else:
            out.append(s)
    if not touched:
        return None
    return out



MUTATIONS: List[tuple] = [
    ("drop_type",            lambda secs: drop_section(secs, 1)),
    ("drop_function",        lambda secs: drop_section(secs, 3)),
    ("drop_export",          lambda secs: drop_section(secs, 7)),
    ("drop_code",            lambda secs: drop_section(secs, 10)),
    ("duplicate_code",       lambda secs: duplicate_section(secs, 10)),
    ("swap_function_type",   lambda secs: swap_adjacent_sections(secs, 1, 3)),
    ("truncate_code_payload", lambda secs: truncate_section_payload(secs, 10, 1)),
]


def primary_export_of(seed: Path) -> Optional[str]:
    """Return the seed's first exported function name."""
    try:
        out = subprocess.check_output(
            ["wasm-objdump", "-x", str(seed)],
            text=True,
            stderr=subprocess.STDOUT,
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None
    matches = re.findall(r'-> "([^"]+)"', out)
    return matches[0] if matches else None


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate section-aware mutated Wasm files from seed corpus."
    )
    parser.add_argument("--seed-dir", type=Path, default=Path("corpus/seeds/basic/wasm"))
    parser.add_argument("--out-dir",  type=Path, default=Path("corpus/generated/section_mutation/wasm"))
    parser.add_argument("--log",      type=Path, default=Path("corpus/generated/section_mutation/mutation_log.jsonl"))
    parser.add_argument("--manifest", type=Path, default=Path("corpus/generated/section_mutation/manifest.json"))
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    args.log.parent.mkdir(parents=True, exist_ok=True)

    seed_files = sorted(args.seed_dir.glob("*.wasm"))
    if not seed_files:
        raise SystemExit(f"No seed .wasm files in {args.seed_dir}")

    written = 0
    skipped = 0
    manifest: dict = {}

    with args.log.open("w", encoding="utf-8") as log:
        for seed in seed_files:
            data = seed.read_bytes()
            try:
                sections = parse_sections(data)
            except ValueError as e:
                print(f"  [skip] {seed.name}: parse failed: {e}")
                continue

            export_name = primary_export_of(seed)
            if export_name is None:
                print(f"  [warn] {seed.name}: cannot determine export; mutated copies may be skipped at run time")

            for mut_name, mut_fn in MUTATIONS:
                result = mut_fn(sections)
                if result is None:
                    skipped += 1
                    continue

                out_bytes = emit_sections(result)
                out_path = args.out_dir / f"{seed.stem}.{mut_name}.wasm"
                out_path.write_bytes(out_bytes)
                written += 1

                has_export_section = any(s.id == 7 for s in result)
                if export_name is not None and has_export_section:
                    manifest[str(out_path).replace("\\", "/")] = export_name

                log.write(json.dumps({
                    "seed": seed.name,
                    "mutation": mut_name,
                    "output": out_path.name,
                    "input_sections":  [SECTION_NAMES.get(s.id, str(s.id)) for s in sections],
                    "output_sections": [SECTION_NAMES.get(s.id, str(s.id)) for s in result],
                    "input_size":  len(data),
                    "output_size": len(out_bytes),
                }) + "\n")

    args.manifest.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    print(f"Wrote {written} section-mutated .wasm files to {args.out_dir}")
    print(f"Skipped {skipped} (target section not present in seed)")
    print(f"Wrote {len(manifest)} manifest entries to {args.manifest}")
    print(f"Wrote mutation log to {args.log}")


if __name__ == "__main__":
    main()
