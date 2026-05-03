#!/usr/bin/env python3
import json
import subprocess
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Optional


@dataclass
class RunResult:
    runtime: str
    runtime_version: str
    wasm_path: str
    status: str               # ok | timeout | error
    exit_code: Optional[int]
    duration_ms: int
    stdout: str
    stderr: str


def run_cmd(cmd: list[str], timeout_s: int) -> tuple[str, str, Optional[int], str, int]:
    """
    Returns (stdout, stderr, exit_code, status, duration_ms)
    status: ok | timeout | error
    """
    start = time.perf_counter()
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout_s,
        )
        dur_ms = int((time.perf_counter() - start) * 1000)
        return proc.stdout, proc.stderr, proc.returncode, "ok", dur_ms
    except subprocess.TimeoutExpired as e:
        dur_ms = int((time.perf_counter() - start) * 1000)
        out = e.stdout or ""
        err = e.stderr or ""
        return out, err, None, "timeout", dur_ms
    except Exception as e:
        dur_ms = int((time.perf_counter() - start) * 1000)
        return "", str(e), None, "error", dur_ms


def get_version(cmd: list[str]) -> str:
    try:
        out = subprocess.check_output(cmd, text=True).strip()
        return out
    except Exception:
        return "unknown"


def run_wasmtime(wasm_path: str, timeout_s: int) -> RunResult:
    version = get_version(["wasmtime", "--version"])
    stdout, stderr, code, status, dur = run_cmd(
        ["wasmtime", "run", wasm_path, "--invoke", "main"],
        timeout_s=timeout_s,
    )
    return RunResult(
        runtime="wasmtime",
        runtime_version=version,
        wasm_path=wasm_path,
        status=status,
        exit_code=code,
        duration_ms=dur,
        stdout=stdout.strip(),
        stderr=stderr.strip(),
    )


def run_wasmer(wasm_path: str, timeout_s: int) -> RunResult:
    version = get_version(["wasmer", "--version"])
    stdout, stderr, code, status, dur = run_cmd(
        ["wasmer", "run", wasm_path, "--invoke", "main"],
        timeout_s=timeout_s,
    )
    return RunResult(
        runtime="wasmer",
        runtime_version=version,
        wasm_path=wasm_path,
        status=status,
        exit_code=code,
        duration_ms=dur,
        stdout=stdout.strip(),
        stderr=stderr.strip(),
    )


def main() -> None:
    wasm = "corpus/seeds/basic/wasm/const42.wasm"
    timeout_s = 2

    results_dir = Path("results")
    results_dir.mkdir(parents=True, exist_ok=True)

    results = [
        asdict(run_wasmtime(wasm, timeout_s)),
        asdict(run_wasmer(wasm, timeout_s)),
    ]

    out_path = results_dir / "run_one.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"Wrote: {out_path}")


if __name__ == "__main__":
    main()
