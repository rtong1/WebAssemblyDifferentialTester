#!/usr/bin/env python3
import argparse
import json
import random
from pathlib import Path


def choose_mutation_offsets(
    size: int,
    flips: int,
    skip_prefix: int,
    tail_fraction: float,
):
    """Choose byte offsets for mutation."""
    if size <= skip_prefix:
        raise ValueError(
            f"Input too small to mutate safely: size={size}, skip_prefix={skip_prefix}"
        )

    tail_start = max(skip_prefix, int(size * (1.0 - tail_fraction)))

    if tail_start >= size:
        tail_start = skip_prefix

    available = size - tail_start
    if available <= 0:
        raise ValueError(
            f"No bytes available for mutation: size={size}, tail_start={tail_start}"
        )

    actual_flips = min(flips, available)
    offsets = set()

    while len(offsets) < actual_flips:
        offsets.add(random.randrange(tail_start, size))

    return sorted(offsets), tail_start


def mutate_bytes(
    data: bytearray,
    flips: int,
    skip_prefix: int,
    tail_fraction: float,
):
    """Mutate a copy of the input bytes."""
    mutated = bytearray(data)

    offsets, tail_start = choose_mutation_offsets(
        size=len(mutated),
        flips=flips,
        skip_prefix=skip_prefix,
        tail_fraction=tail_fraction,
    )

    changes = []

    for offset in offsets:
        old_val = mutated[offset]
        new_val = random.randrange(256)

        while new_val == old_val:
            new_val = random.randrange(256)

        mutated[offset] = new_val

        changes.append(
            {
                "offset": offset,
                "old": old_val,
                "new": new_val,
            }
        )

    return mutated, changes, tail_start


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate safer mutated Wasm files from all seed .wasm files."
    )
    parser.add_argument(
        "--seed-dir",
        type=Path,
        default=Path("corpus/seeds/basic/wasm"),
        help="Directory containing seed .wasm files",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("corpus/generated/byte_mutation/safe"),
        help="Directory where mutated .wasm files will be written",
    )
    parser.add_argument(
        "--count",
        type=int,
        default=10,
        help="Number of mutated outputs to generate per seed file",
    )
    parser.add_argument(
        "--flips",
        type=int,
        default=1,
        help="Number of byte flips per output file",
    )
    parser.add_argument(
        "--skip-prefix",
        type=int,
        default=16,
        help="Number of initial bytes to avoid mutating",
    )
    parser.add_argument(
        "--tail-fraction",
        type=float,
        default=0.5,
        help=(
            "Only mutate in the final fraction of the file. "
            "Example: 0.5 means mutate only in the last 50%%."
        ),
    )
    parser.add_argument(
        "--rand-seed",
        type=int,
        default=1337,
        help="Random seed for reproducibility",
    )
    args = parser.parse_args()

    if not (0.0 < args.tail_fraction <= 1.0):
        raise SystemExit("--tail-fraction must be in the range (0.0, 1.0]")

    random.seed(args.rand_seed)

    args.out_dir.mkdir(parents=True, exist_ok=True)

    seed_files = sorted(args.seed_dir.glob("*.wasm"))
    if not seed_files:
        raise SystemExit(f"No seed .wasm files found in {args.seed_dir}")

    log_path = args.out_dir / "mutation_log.jsonl"

    total_written = 0
    with log_path.open("w", encoding="utf-8") as log_file:
        for seed_file in seed_files:
            original = bytearray(seed_file.read_bytes())
            stem = seed_file.stem

            for i in range(args.count):
                mutated, changes, tail_start = mutate_bytes(
                    data=original,
                    flips=args.flips,
                    skip_prefix=args.skip_prefix,
                    tail_fraction=args.tail_fraction,
                )

                out_path = args.out_dir / f"{stem}.mut{i:03d}.wasm"
                out_path.write_bytes(mutated)

                log_entry = {
                    "seed": seed_file.name,
                    "output": out_path.name,
                    "skip_prefix": args.skip_prefix,
                    "tail_fraction": args.tail_fraction,
                    "tail_start": tail_start,
                    "flips": changes,
                }
                log_file.write(json.dumps(log_entry) + "\n")

                total_written += 1

    print(f"Wrote {total_written} mutated files to {args.out_dir}")
    print(f"Wrote mutation log to {log_path}")


if __name__ == "__main__":
    main()
