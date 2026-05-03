#!/usr/bin/env python3
import argparse
import json
import random
from pathlib import Path


MUTATION_RULES = [
    ("i32.add", "i32.sub"),
    ("i32.sub", "i32.add"),
    ("i32.mul", "i32.add"),
    ("i32.const 0", "i32.const 1"),
    ("i32.const 1", "i32.const 2"),
]


def find_applicable_rules(text: str):
    matches = []
    for old, new in MUTATION_RULES:
        if old in text:
            matches.append((old, new))
    return matches


def apply_one_mutation(text: str):
    applicable = find_applicable_rules(text)
    if not applicable:
        return text, None

    old, new = random.choice(applicable)
    mutated = text.replace(old, new, 1)

    return mutated, {"from": old, "to": new}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate simple WAT-level mutations."
    )
    parser.add_argument(
        "--seed-dir",
        type=Path,
        default=Path("corpus/generated/wat_mutation/seeds"),
        help="Directory containing seed .wat files",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("corpus/generated/wat_mutation/wat"),
        help="Directory to write mutated .wat files",
    )
    parser.add_argument(
        "--count",
        type=int,
        default=3,
        help="Number of mutated outputs to generate per seed file",
    )
    parser.add_argument(
        "--rand-seed",
        type=int,
        default=1337,
        help="Random seed for reproducibility",
    )
    args = parser.parse_args()

    random.seed(args.rand_seed)
    args.out_dir.mkdir(parents=True, exist_ok=True)

    seed_files = sorted(args.seed_dir.glob("*.wat"))
    if not seed_files:
        raise SystemExit(f"No .wat files found in {args.seed_dir}")

    log_path = args.out_dir / "mutation_log.jsonl"
    total_written = 0

    with log_path.open("w", encoding="utf-8") as log_file:
        for seed_file in seed_files:
            original_text = seed_file.read_text(encoding="utf-8")
            stem = seed_file.stem

            for i in range(args.count):
                mutated_text, mutation_info = apply_one_mutation(original_text)

                if mutation_info is None:
                    continue

                out_path = args.out_dir / f"{stem}.mut{i:03d}.wat"
                out_path.write_text(mutated_text, encoding="utf-8")

                log_entry = {
                    "seed": seed_file.name,
                    "output": out_path.name,
                    "mutation": mutation_info,
                }
                log_file.write(json.dumps(log_entry) + "\n")
                total_written += 1

    print(f"Wrote {total_written} mutated WAT files to {args.out_dir}")
    print(f"Wrote mutation log to {log_path}")


if __name__ == "__main__":
    main()
