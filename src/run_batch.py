#!/usr/bin/env python3
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class RunRecord:
    test_id: str
    wasm_path: str
    runtime: str
    runtime_version: str
    status: str
    exit_code: Optional[int]
    duration_ms: int
    stdout: str
    stderr: str
    function_return: Optional[str] = None


TRAP_PATTERNS = [
    re.compile(r"divide by zero", re.IGNORECASE),
    re.compile(r"unreachable", re.IGNORECASE),
    re.compile(r"out of bounds", re.IGNORECASE),
    re.compile(r"wasm trap", re.IGNORECASE),
    re.compile(r"\btrap\b", re.IGNORECASE),
    re.compile(r"RuntimeError", re.IGNORECASE),
]

VALIDATION_PATTERNS = [
    re.compile(r"type mismatch", re.IGNORECASE),
    re.compile(r"unknown (opcode|operator)", re.IGNORECASE),
    re.compile(r"section size mismatch", re.IGNORECASE),
    re.compile(r"trailing bytes", re.IGNORECASE),
    re.compile(r"unexpected end", re.IGNORECASE),
    re.compile(r"failed to parse", re.IGNORECASE),
    re.compile(r"unknown binary version", re.IGNORECASE),
    re.compile(r"Unable to compile", re.IGNORECASE),
    re.compile(r"compile error: Validate", re.IGNORECASE),
    re.compile(r"Missing export", re.IGNORECASE),
    re.compile(r"\bmalformed\b", re.IGNORECASE),
    re.compile(r"unexpected", re.IGNORECASE),
    re.compile(r"validation", re.IGNORECASE),
    re.compile(r"\binvalid\b", re.IGNORECASE),
    re.compile(r"is not a function", re.IGNORECASE),
    re.compile(r"too (?:few|many) parameters", re.IGNORECASE),
    re.compile(r"not enough arguments", re.IGNORECASE),
    re.compile(r"argument .*required", re.IGNORECASE),
    re.compile(r"type incompatibility", re.IGNORECASE),
    re.compile(r"doesn'?t export a function", re.IGNORECASE),
    re.compile(r"incompatible export type", re.IGNORECASE),
]

RUNTIME_ERROR_PATTERNS = [
    re.compile(r"internal error", re.IGNORECASE),
    re.compile(r"assertion (failed|error)", re.IGNORECASE),
    re.compile(r"segmentation fault", re.IGNORECASE),
    re.compile(r"\bsigsegv\b", re.IGNORECASE),
    re.compile(r"\bpanic\b", re.IGNORECASE),
    re.compile(r"\babort\b(?! due to)", re.IGNORECASE),
    re.compile(r"signal: (killed|terminated|abort)", re.IGNORECASE),
    re.compile(r"thread '.*' panicked", re.IGNORECASE),
    re.compile(r"stack overflow", re.IGNORECASE),
    re.compile(r"out of memory", re.IGNORECASE),
]

CRASH_EXIT_CODES = frozenset({132, 133, 134, 135, 136, 137, 138, 139})

DEFAULT_CORPORA_CONFIG = Path("config/corpora.json")


def canonical_return_value(value: Any, return_type: Optional[str] = None) -> Optional[str]:
    """Normalize a function return value."""
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from src.float_canon import is_bits_str, f32_to_bits_str, f64_to_bits_str, i64_to_bits_str

    if value is None:
        return None
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, str):
        s = value.strip()
        if s == "":
            return None
        if is_bits_str(s):
            return s
        if return_type == "f32":
            try:
                return f32_to_bits_str(float(s))
            except (ValueError, OverflowError):
                pass
        if return_type == "f64":
            try:
                return f64_to_bits_str(float(s))
            except (ValueError, OverflowError):
                pass
        if return_type == "i64":
            try:
                return i64_to_bits_str(int(s))
            except (ValueError, OverflowError):
                pass
        try:
            return _canonical_number_str(float(s))
        except ValueError:
            return s
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, int):
        if return_type == "i64":
            return i64_to_bits_str(value)
        return str(value)
    if isinstance(value, float):
        if return_type == "f32":
            return f32_to_bits_str(value)
        if return_type == "f64":
            return f64_to_bits_str(value)
        return _canonical_number_str(value)
    return str(value)


def _canonical_number_str(f: float) -> str:
    if f != f:
        return "NaN"
    if f == float("inf"):
        return "Infinity"
    if f == float("-inf"):
        return "-Infinity"
    if f.is_integer() and abs(f) < 1e15:
        return str(int(f))
    return repr(f)


def resolve_bin(name: str) -> str:
    path = shutil.which(name)
    if path:
        return path
    raise FileNotFoundError(
        f"Could not find '{name}' in PATH. PATH={os.environ.get('PATH', '')}"
    )


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def run_cmd(cmd: List[str], timeout_s: int) -> Tuple[str, str, Optional[int], str, int]:
    """Run a command with timeout."""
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
        return proc.stdout, proc.stderr, proc.returncode, "ok", dur_ms
    except subprocess.TimeoutExpired as e:
        dur_ms = int((time.perf_counter() - start) * 1000)
        out = e.stdout or ""
        err = e.stderr or ""
        return out, err, None, "timeout", dur_ms
    except Exception as e:
        dur_ms = int((time.perf_counter() - start) * 1000)
        return "", str(e), None, "error", dur_ms


def get_version(cmd: List[str]) -> str:
    try:
        out = subprocess.check_output(cmd, text=True).strip()
        return out
    except Exception:
        return "unknown"


def has_export(wasm_path: str, export_name: str) -> bool:
    """Check whether a module exports a name."""
    try:
        out = subprocess.check_output(
            ["wasm-objdump", "-x", wasm_path],
            text=True,
            stderr=subprocess.STDOUT,
        )
        return f'-> "{export_name}"' in out
    except Exception:
        return False


def load_corpus_entries(config_path: Path = DEFAULT_CORPORA_CONFIG) -> List[Dict[str, Any]]:
    """Load active corpus entries."""
    if not config_path.exists():
        raise SystemExit(f"Missing corpus config: {config_path}")

    data = json.loads(config_path.read_text(encoding="utf-8-sig"))
    entries = data.get("corpora", data) if isinstance(data, dict) else data
    if not isinstance(entries, list):
        raise SystemExit(f"Invalid corpus config format: {config_path}")

    active_entries: List[Dict[str, Any]] = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        if entry.get("active", True) is False:
            continue
        active_entries.append(entry)
    return active_entries


def load_corpus_dirs(config_path: Path = DEFAULT_CORPORA_CONFIG) -> List[Path]:
    dirs: List[Path] = []
    for entry in load_corpus_entries(config_path):
        wasm_dir = entry.get("wasm_dir")
        if isinstance(wasm_dir, str) and wasm_dir:
            dirs.append(Path(wasm_dir))
    return dirs


def load_manifest_map() -> Dict[str, Any]:
    """Merge corpus manifests."""
    manifest_paths: List[Path] = []
    for entry in load_corpus_entries():
        manifest = entry.get("manifest")
        if isinstance(manifest, str) and manifest:
            manifest_paths.append(Path(manifest))

    merged: Dict[str, Any] = {}
    for p in manifest_paths:
        if not p.exists():
            continue
        try:
            merged.update(json.loads(p.read_text(encoding="utf-8-sig")))
        except Exception:
            continue
    return merged


def manifest_entry_for(wasm_path: str, manifest: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Normalize one manifest entry."""
    key = wasm_path.replace("\\", "/")
    if key not in manifest:
        return None

    entry = manifest[key]

    if isinstance(entry, str):
        return {"export": entry, "args": [], "return_type": None}

    if isinstance(entry, dict):
        export_name = entry.get("export")
        args = entry.get("args", [])
        return_type = entry.get("return_type")

        if not isinstance(export_name, str) or not export_name:
            return None
        if not isinstance(args, list):
            return None
        if return_type is not None and return_type not in ("f32", "f64", "i32", "i64"):
            return_type = None

        return {
            "export": export_name,
            "args": [str(x) for x in args],
            "return_type": return_type,
        }

    return None


def choose_entrypoint(wasm_path: str, manifest: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Choose an export to invoke."""
    manifest_entry = manifest_entry_for(wasm_path, manifest)
    if manifest_entry is not None:
        return manifest_entry

    for name in ("_start", "entry", "main"):
        if has_export(wasm_path, name):
            return {"export": name, "args": [], "return_type": None}

    return None


def classify_status(raw_status: str, exit_code: Optional[int], stderr: str) -> str:
    """Classify a runtime outcome."""
    if raw_status == "timeout":
        return "timeout"

    if raw_status == "error":
        return "runtime_error"

    s = (stderr or "").strip()

    if exit_code is not None and exit_code != 0:
        if exit_code in CRASH_EXIT_CODES:
            return "runtime_error"
        for pat in RUNTIME_ERROR_PATTERNS:
            if pat.search(s):
                return "runtime_error"

        for pat in VALIDATION_PATTERNS:
            if pat.search(s):
                return "validation_error"

        for pat in TRAP_PATTERNS:
            if pat.search(s):
                return "trap"

        return "error"

    return "ok"


def make_missing_entry_record(
    runtime: str,
    runtime_version: str,
    wasm_path: str,
) -> RunRecord:
    """Build a missing-entry record."""
    return RunRecord(
        test_id="",
        wasm_path=wasm_path,
        runtime=runtime,
        runtime_version=runtime_version,
        status="validation_error",
        exit_code=None,
        duration_ms=0,
        stdout="",
        stderr="Missing export _start/entry/main/manifest entry",
    )


def build_wasmtime_cmd(wasmtime: str, wasm_path: str, entry_info: Dict[str, Any]) -> List[str]:
    export_name = entry_info["export"]
    args = entry_info["args"]

    if export_name == "_start":
        return [wasmtime, wasm_path]

    return [wasmtime, wasm_path, "--invoke", export_name, *args]


def build_wasmer_cmd(wasmer: str, wasm_path: str, entry_info: Dict[str, Any]) -> List[str]:
    export_name = entry_info["export"]
    args = entry_info["args"]

    if export_name == "_start":
        return [wasmer, "run", wasm_path]

    cmd = [wasmer, "run", wasm_path, "--invoke", export_name]
    if args:
        cmd.append("--")
        cmd.extend(args)
    return cmd


def _invoke_wasmtime_py(wasm_path: str, export_name: str, args: List[str],
                        return_type: Optional[str] = None) -> Tuple[Optional[str], Optional[str], int]:
    """Invoke an export with wasmtime-py."""
    import wasmtime as _wt
    start = time.perf_counter()
    try:
        engine = _wt.Engine()
        store = _wt.Store(engine)
        module = _wt.Module.from_file(engine, wasm_path)
        instance = _wt.Instance(store, module, [])
        fn = instance.exports(store).get(export_name)
        if fn is None:
            dur = int((time.perf_counter() - start) * 1000)
            return None, f"Missing export: {export_name}", dur
        if not isinstance(fn, _wt.Func):
            dur = int((time.perf_counter() - start) * 1000)
            kind = type(fn).__name__
            return None, f"Export '{export_name}' is not a function (it is a {kind})", dur
        coerced = []
        for a in args:
            try:
                coerced.append(int(a))
            except (ValueError, TypeError):
                try:
                    coerced.append(float(a))
                except (ValueError, TypeError):
                    coerced.append(a)
        result = fn(store, *coerced)
        dur = int((time.perf_counter() - start) * 1000)
        return canonical_return_value(result, return_type), None, dur
    except Exception as e:
        dur = int((time.perf_counter() - start) * 1000)
        return None, str(e), dur


def run_wasmtime(wasm_path: str, timeout_s: int, manifest: Dict[str, Any]) -> RunRecord:
    wasmtime = resolve_bin("wasmtime")
    version = get_version([wasmtime, "--version"])

    entry_info = choose_entrypoint(wasm_path, manifest)

    if entry_info is None:
        return make_missing_entry_record("wasmtime", version, wasm_path)

    export_name = entry_info["export"]

    if export_name == "_start":
        cmd = build_wasmtime_cmd(wasmtime, wasm_path, entry_info)
        stdout, stderr, code, raw_status, dur = run_cmd(cmd, timeout_s=timeout_s)
        final_status = classify_status(raw_status, code, stderr)
        return RunRecord(
            test_id="",
            wasm_path=wasm_path,
            runtime="wasmtime",
            runtime_version=version,
            status=final_status,
            exit_code=code,
            duration_ms=dur,
            stdout=(stdout or "").strip(),
            stderr=(stderr or "").strip(),
            function_return=None,
        )

    fn_return, error_msg, dur = _invoke_wasmtime_py(
        wasm_path, export_name, entry_info.get("args", []),
        entry_info.get("return_type"),
    )
    if error_msg is None:
        return RunRecord(
            test_id="",
            wasm_path=wasm_path,
            runtime="wasmtime",
            runtime_version=version,
            status="ok",
            exit_code=0,
            duration_ms=dur,
            stdout="",
            stderr="",
            function_return=fn_return,
        )
    final_status = classify_status("ok", 1, error_msg)
    return RunRecord(
        test_id="",
        wasm_path=wasm_path,
        runtime="wasmtime",
        runtime_version=version,
        status=final_status,
        exit_code=1,
        duration_ms=dur,
        stdout="",
        stderr=error_msg,
        function_return=None,
    )


def run_wasmer(wasm_path: str, timeout_s: int, manifest: Dict[str, Any]) -> RunRecord:
    wasmer = resolve_bin("wasmer")
    version = get_version([wasmer, "--version"])

    entry_info = choose_entrypoint(wasm_path, manifest)

    if entry_info is None:
        return make_missing_entry_record("wasmer", version, wasm_path)

    cmd = build_wasmer_cmd(wasmer, wasm_path, entry_info)
    export_name = entry_info["export"]

    stdout, stderr, code, raw_status, dur = run_cmd(cmd, timeout_s=timeout_s)
    final_status = classify_status(raw_status, code, stderr)

    raw_stdout = (stdout or "").strip()
    if final_status == "ok" and export_name != "_start":
        fn_return = canonical_return_value(raw_stdout, entry_info.get("return_type")) if raw_stdout else None
        program_stdout = ""
    else:
        fn_return = None
        program_stdout = raw_stdout

    return RunRecord(
        test_id="",
        wasm_path=wasm_path,
        runtime="wasmer",
        runtime_version=version,
        status=final_status,
        exit_code=code,
        duration_ms=dur,
        stdout=program_stdout,
        stderr=(stderr or "").strip(),
        function_return=fn_return,
    )


def run_firefox_record(wasm_path: str, timeout_s: int, manifest: Dict[str, Any]) -> Optional[RunRecord]:
    try:
        import sys
        sys.path.insert(0, str(Path(__file__).parent.parent))
        from runners.firefox_runner import run_firefox
    except ImportError:
        return None

    entry_info = choose_entrypoint(wasm_path, manifest)
    if entry_info is None:
        return make_missing_entry_record("firefox", "spidermonkey", wasm_path)

    rt = entry_info.get("return_type")
    result = run_firefox(wasm_path, entry_info["export"], entry_info.get("args", []), timeout_s,
                         return_type=rt)
    raw_fn_return = result.get("function_return")
    return RunRecord(
        test_id="",
        wasm_path=wasm_path,
        runtime="firefox",
        runtime_version=result["runtime_version"],
        status=result["status"],
        exit_code=result["exit_code"],
        duration_ms=result["duration_ms"],
        stdout=result["stdout"],
        stderr=result["stderr"],
        function_return=canonical_return_value(raw_fn_return, rt) if raw_fn_return is not None else None,
    )


def run_chrome_record(wasm_path: str, timeout_s: int, manifest: Dict[str, Any]) -> Optional[RunRecord]:
    try:
        import sys
        sys.path.insert(0, str(Path(__file__).parent.parent))
        from runners.chrome_runner import run_chrome
    except ImportError:
        return None

    entry_info = choose_entrypoint(wasm_path, manifest)
    if entry_info is None:
        return make_missing_entry_record("chrome", "chromium", wasm_path)

    rt = entry_info.get("return_type")
    result = run_chrome(wasm_path, entry_info["export"], entry_info.get("args", []), timeout_s,
                        return_type=rt)
    raw_fn_return = result.get("function_return")
    return RunRecord(
        test_id="",
        wasm_path=wasm_path,
        runtime="chrome",
        runtime_version=result["runtime_version"],
        status=result["status"],
        exit_code=result["exit_code"],
        duration_ms=result["duration_ms"],
        stdout=result["stdout"],
        stderr=result["stderr"],
        function_return=canonical_return_value(raw_fn_return, rt) if raw_fn_return is not None else None,
    )


def _run_one_file(wasm: Path, timeout_s: int, manifest: Dict[str, Any],
                  chrome_browser=None, firefox_browser=None) -> List[RunRecord]:
    """Run all runtimes on one module."""
    test_id = sha256_file(wasm)
    recs: List[RunRecord] = [
        run_wasmtime(str(wasm), timeout_s, manifest),
        run_wasmer(str(wasm), timeout_s, manifest),
    ]

    try:
        sys.path.insert(0, str(Path(__file__).parent.parent))
        from runners.chrome_runner import run_chrome
        entry_info = choose_entrypoint(str(wasm), manifest)
        if entry_info is None:
            recs.append(make_missing_entry_record("chrome", "chromium", str(wasm)))
        else:
            rt = entry_info.get("return_type")
            result = run_chrome(str(wasm), entry_info["export"],
                                entry_info.get("args", []), timeout_s,
                                browser=chrome_browser, return_type=rt)
            raw = result.get("function_return")
            recs.append(RunRecord(
                test_id="", wasm_path=str(wasm), runtime="chrome",
                runtime_version=result["runtime_version"],
                status=result["status"], exit_code=result["exit_code"],
                duration_ms=result["duration_ms"],
                stdout=result["stdout"], stderr=result["stderr"],
                function_return=canonical_return_value(raw, rt) if raw is not None else None,
            ))
    except ImportError:
        pass

    try:
        from runners.firefox_runner import run_firefox
        entry_info = choose_entrypoint(str(wasm), manifest)
        if entry_info is None:
            recs.append(make_missing_entry_record("firefox", "spidermonkey", str(wasm)))
        else:
            rt = entry_info.get("return_type")
            result = run_firefox(str(wasm), entry_info["export"],
                                 entry_info.get("args", []), timeout_s,
                                 browser=firefox_browser, return_type=rt)
            raw = result.get("function_return")
            recs.append(RunRecord(
                test_id="", wasm_path=str(wasm), runtime="firefox",
                runtime_version=result["runtime_version"],
                status=result["status"], exit_code=result["exit_code"],
                duration_ms=result["duration_ms"],
                stdout=result["stdout"], stderr=result["stderr"],
                function_return=canonical_return_value(raw, rt) if raw is not None else None,
            ))
    except ImportError:
        pass

    for r in recs:
        r.test_id = test_id
    return recs


def main() -> None:
    import argparse
    import os
    from concurrent.futures import ThreadPoolExecutor, as_completed
    import threading

    parser = argparse.ArgumentParser(description="Run wasm differential testing campaign.")
    parser.add_argument("--timeout", type=int, default=2,
                        help="Per-runtime timeout in seconds (default: 2)")
    parser.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 4) // 2),
                        help="Parallel worker threads (default: cpu_count // 2)")
    parser.add_argument("--out", default="results/campaign.jsonl",
                        help="Output JSONL path (default: results/campaign.jsonl)")
    args = parser.parse_args()

    corpus_dirs = load_corpus_dirs()
    out_path = Path(args.out)
    timeout_s = args.timeout
    n_workers = args.workers

    Path("results").mkdir(parents=True, exist_ok=True)
    manifest = load_manifest_map()

    wasm_files = []
    for corpus_dir in corpus_dirs:
        if corpus_dir.exists():
            wasm_files.extend(sorted(corpus_dir.rglob("*.wasm")))

    if not wasm_files:
        raise SystemExit(
            f"No .wasm files found under: {', '.join(str(d) for d in corpus_dirs)}"
        )

    print(f"Running {len(wasm_files)} files with {n_workers} worker(s), timeout={timeout_s}s")

    _tls = threading.local()

    def get_browsers():
        if not getattr(_tls, "initialized", False):
            try:
                from playwright.sync_api import sync_playwright
                _tls.pw = sync_playwright().start()
                _tls.chrome  = _tls.pw.chromium.launch()
                _tls.firefox = _tls.pw.firefox.launch()
            except Exception:
                _tls.pw = None
                _tls.chrome = None
                _tls.firefox = None
            _tls.initialized = True
        return _tls.chrome, _tls.firefox

    out_path.write_text("", encoding="utf-8")
    write_lock = threading.Lock()
    total_runs = 0

    def process(wasm: Path) -> List[RunRecord]:
        chrome_b, firefox_b = get_browsers()
        return _run_one_file(wasm, timeout_s, manifest, chrome_b, firefox_b)

    with ThreadPoolExecutor(max_workers=n_workers) as pool:
        futures = {pool.submit(process, w): w for w in wasm_files}
        done = 0
        with out_path.open("a", encoding="utf-8") as f:
            for future in as_completed(futures):
                recs = future.result()
                with write_lock:
                    for r in recs:
                        f.write(json.dumps(asdict(r)) + "\n")
                done += 1
                total_runs += len(recs)

    print(f"Wrote {total_runs} run records to {out_path}")


if __name__ == "__main__":
    main()
