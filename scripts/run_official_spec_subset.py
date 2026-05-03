#!/usr/bin/env python3
"""Run the official spec baseline subset."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import time
from collections import Counter
from pathlib import Path
from typing import Any


DEFAULT_WAST_DIR = Path("corpus/baseline/official_spec_core/wast")
DEFAULT_OUT_DIR = Path("results/official_spec_core")


def resolve_bin(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise SystemExit(f"Could not find required tool in PATH: {name}")
    return path


def run_cmd(cmd: list[str], timeout_s: int) -> tuple[int | None, str, str, int]:
    start = time.perf_counter()
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_s,
        )
        dur_ms = int((time.perf_counter() - start) * 1000)
        return proc.returncode, proc.stdout, proc.stderr, dur_ms
    except subprocess.TimeoutExpired as exc:
        dur_ms = int((time.perf_counter() - start) * 1000)
        return None, exc.stdout or "", exc.stderr or "timeout", dur_ms


def load_command_counts(json_path: Path) -> tuple[int, dict[str, int]]:
    data: dict[str, Any] = json.loads(json_path.read_text(encoding="utf-8"))
    commands = data.get("commands", [])
    counts = Counter(
        command.get("type", "unknown")
        for command in commands
        if isinstance(command, dict)
    )
    return len(commands), dict(sorted(counts.items()))


def short_text(text: str, limit: int = 2000) -> str:
    text = (text or "").strip()
    if len(text) <= limit:
        return text
    return text[:limit] + "\n... truncated ..."


def write_metrics(out_dir: Path, records: list[dict[str, Any]]) -> None:
    status_counts = Counter(record["status"] for record in records)
    command_total = sum(record.get("command_count", 0) for record in records)
    command_type_counts: Counter[str] = Counter()
    for record in records:
        command_type_counts.update(record.get("command_type_counts", {}))

    lines = [
        "# Official Spec Core Baseline Metrics",
        "",
        f"- Test scripts: {len(records)}",
        f"- Total spec commands: {command_total}",
        "",
        "## Status Counts",
        "",
    ]
    for status, count in sorted(status_counts.items()):
        lines.append(f"- `{status}`: {count}")

    lines.extend(["", "## Command Type Counts", ""])
    for command_type, count in sorted(command_type_counts.items()):
        lines.append(f"- `{command_type}`: {count}")

    failures = [record for record in records if record["status"] != "passed"]
    if failures:
        lines.extend(["", "## Failures", ""])
        for record in failures:
            lines.append(f"- `{record['wast']}`: {record['status']}")

    (out_dir / "metrics.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run the selected official WebAssembly Core spec baseline subset."
    )
    parser.add_argument("--wast-dir", type=Path, default=DEFAULT_WAST_DIR)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--timeout", type=int, default=30)
    args = parser.parse_args()

    wast_dir: Path = args.wast_dir
    out_dir: Path = args.out_dir
    generated_dir = out_dir / "generated"
    out_dir.mkdir(parents=True, exist_ok=True)
    generated_dir.mkdir(parents=True, exist_ok=True)

    wast2json = resolve_bin("wast2json")
    spectest_interp = resolve_bin("spectest-interp")

    wast_files = sorted(wast_dir.glob("*.wast"))
    if not wast_files:
        raise SystemExit(f"No .wast files found in {wast_dir}")

    records: list[dict[str, Any]] = []
    for wast_path in wast_files:
        json_path = generated_dir / f"{wast_path.stem}.json"
        record: dict[str, Any] = {
            "wast": str(wast_path).replace("\\", "/"),
            "json": str(json_path).replace("\\", "/"),
            "status": "unknown",
        }

        code, stdout, stderr, dur_ms = run_cmd(
            [wast2json, "--enable-all", str(wast_path), "-o", str(json_path)],
            timeout_s=args.timeout,
        )
        record["wast2json"] = {
            "exit_code": code,
            "duration_ms": dur_ms,
            "stdout": short_text(stdout),
            "stderr": short_text(stderr),
        }
        if code != 0:
            record["status"] = "wast2json_failed" if code is not None else "wast2json_timeout"
            records.append(record)
            continue

        command_count, command_type_counts = load_command_counts(json_path)
        record["command_count"] = command_count
        record["command_type_counts"] = command_type_counts

        code, stdout, stderr, dur_ms = run_cmd(
            [spectest_interp, "--enable-all", str(json_path)],
            timeout_s=args.timeout,
        )
        record["spectest_interp"] = {
            "exit_code": code,
            "duration_ms": dur_ms,
            "stdout": short_text(stdout),
            "stderr": short_text(stderr),
        }
        if code != 0:
            record["status"] = "spectest_failed" if code is not None else "spectest_timeout"
        else:
            record["status"] = "passed"
        records.append(record)

    summary = {
        "wast_dir": str(wast_dir).replace("\\", "/"),
        "out_dir": str(out_dir).replace("\\", "/"),
        "tooling": {
            "wast2json": wast2json,
            "spectest-interp": spectest_interp,
        },
        "records": records,
    }
    (out_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    write_metrics(out_dir, records)

    passed = sum(1 for record in records if record["status"] == "passed")
    print(f"Official spec baseline: {passed}/{len(records)} passed")
    print(f"Wrote {out_dir / 'summary.json'}")
    print(f"Wrote {out_dir / 'metrics.md'}")

    return 0 if passed == len(records) else 1


if __name__ == "__main__":
    raise SystemExit(main())
