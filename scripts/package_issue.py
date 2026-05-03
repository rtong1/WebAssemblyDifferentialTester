#!/usr/bin/env python3
"""Package a minimized repro into ISSUE.md."""

from __future__ import annotations

import argparse
import hashlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def run(cmd: list[str], **kw) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=15,
            encoding="utf-8",
            errors="replace",
            **kw,
        )
        return proc.returncode, (proc.stdout or "").strip(), (proc.stderr or "").strip()
    except subprocess.TimeoutExpired:
        return -1, "", "timeout"
    except FileNotFoundError as exc:
        return -2, "", str(exc)


def hex_dump(data: bytes, width: int = 16) -> str:
    lines: list[str] = []
    for i in range(0, len(data), width):
        chunk = data[i : i + width]
        hex_part = " ".join(f"{b:02x}" for b in chunk)
        ascii_part = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
        lines.append(f"{i:08x}  {hex_part:<{width * 3}}  |{ascii_part}|")
    return "\n".join(lines)


def first_error_line(stderr: str) -> str:
    lines = [line.strip() for line in (stderr or "").splitlines() if line.strip()]
    for line in lines:
        if "unsupported init expr" in line or "Unsupported feature" in line:
            marker = line.find("1:")
            return line[marker:] if marker >= 0 else line
    return lines[-1] if lines else "OK"


def tool_version(tool: str, args: list[str]) -> str:
    path = shutil.which(tool)
    if not path:
        return f"{tool} not found"
    code, out, err = run([path, *args])
    if code == 0 and out:
        return out.splitlines()[0].strip()
    if code == 0 and err:
        return err.splitlines()[0].strip()
    return "unknown"


def build_issue(
    *,
    wat_text: str,
    sha: str,
    size: int,
    dump: str,
    wabt_version: str,
    wasmtime_version: str,
    wasmer_version: str,
    wasmer_compile_error: str,
) -> str:
    return f"""# Wasmer compile/run rejects spec-compliant `global.get` element init expression


Wasmer's compiler/runtime path rejects a {size}-byte WebAssembly module that is
accepted by WABT and Wasmtime. The module uses `global.get` as a constant
element expression inside a declarative element segment.

This is not a Wasmer parser/validator rejection: `wasmer validate
--enable-reference-types` accepts the module. The failure happens when Wasmer
translates/compiles the module for `compile` or `run`.


```wat
{wat_text}
```

This source compiles to the {size}-byte `minimal.wasm` included in this repro.


```bash
wat2wasm minimal.wat -o minimal.wasm

wasm-validate --enable-all minimal.wasm
wasmtime compile minimal.wasm -o minimal.wasmtime.cwasm

wasmer validate --enable-reference-types minimal.wasm
wasmer compile --enable-reference-types minimal.wasm -o minimal.wasmu
wasmer run --enable-reference-types minimal.wasm --invoke __none__
```

Expected Wasmer behavior: the module should compile successfully, or at least
not fail during translation with an unsupported init expression error.

Observed Wasmer behavior:

```text
{wasmer_compile_error}
```


| Runtime / tool | Version tested | Behavior |
| --- | --- | --- |
| `wasm-validate` | {wabt_version} | Accepts |
| `wasmtime compile` | {wasmtime_version} | Accepts |
| `wasmer validate --enable-reference-types` | {wasmer_version} | Accepts |
| `wasmer compile/run --enable-reference-types` | {wasmer_version} | Rejects during compile/translation |

Note: `wasmtime run minimal.wasm` is not the right acceptance check here because
the module imports `env.g` and no host import is provided. `wasmtime compile`
or API-level validation is the relevant comparison.


The WebAssembly Core Specification defines element segment entries as constant
element expressions, and constant expressions include `global.get` where the
referenced global exists in the validation context.

Relevant spec pages:

- Constant expressions: https://webassembly.github.io/spec/core/valid/instructions.html#constant-expressions
- Element segment validation: https://webassembly.github.io/spec/core/valid/modules.html#element-segments
- Element segment syntax: https://webassembly.github.io/spec/core/syntax/modules.html#element-segments

In this module, `(import "env" "g" (global funcref))` declares an immutable
imported global. The element expression `(global.get 0)` references that
imported global and has type `funcref`, matching the element segment type.

WABT and Wasmtime accepting the module, plus Wasmer's own `validate` command
accepting it, indicate that the Wasm is valid. The issue appears to be in
Wasmer's compile/translation support for `GlobalGet` in element section init
expressions.


- SHA-256: `{sha}`
- Size: {size} bytes


```text
{dump}
```


Found via differential testing. A generated corpus was checked across WABT,
Wasmtime, and Wasmer. This module was minimized from candidates where WABT and
Wasmtime accepted the module while Wasmer failed with `unsupported init expr`
for `global.get` in an element segment.

---

Reported via the WASM Differential Tester project.
"""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repro", required=True, help="Path to repros/<hash>/")
    args = parser.parse_args()

    repro_dir = Path(args.repro).resolve()
    wasm = repro_dir / "minimal.wasm"
    wat = repro_dir / "minimal.wat"

    if not wasm.exists():
        print(f"ERROR: {wasm} not found", file=sys.stderr)
        return 1

    wasm_bytes = wasm.read_bytes()
    sha = hashlib.sha256(wasm_bytes).hexdigest()
    size = len(wasm_bytes)

    if wat.exists():
        wat_text = wat.read_text(encoding="utf-8").rstrip()
    else:
        wasm2wat = shutil.which("wasm2wat")
        if not wasm2wat:
            wat_text = "(wasm2wat not found; could not decompile)"
        else:
            code, out, _ = run([wasm2wat, "--enable-all", str(wasm)])
            wat_text = out if code == 0 else "(wasm2wat failed)"

    wasm_validate = shutil.which("wasm-validate")
    wasmtime = shutil.which("wasmtime")
    wasmer = shutil.which("wasmer")

    if not wasm_validate or not wasmtime or not wasmer:
        missing = [
            name
            for name, path in [
                ("wasm-validate", wasm_validate),
                ("wasmtime", wasmtime),
                ("wasmer", wasmer),
            ]
            if not path
        ]
        print(f"ERROR: missing required tools: {', '.join(missing)}", file=sys.stderr)
        return 1

    wabt_version = tool_version("wasm-validate", ["--version"])
    wasmtime_version = tool_version("wasmtime", ["--version"])
    wasmer_version = tool_version("wasmer", ["--version"])

    wabt_code, _, wabt_err = run([wasm_validate, "--enable-all", str(wasm)])

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        wt_out = tmp_dir / "module.wasmtime.cwasm"
        ws_out = tmp_dir / "module.wasmu"
        wt_code, _, wt_err = run([wasmtime, "compile", str(wasm), "-o", str(wt_out)])
        ws_val_code, _, ws_val_err = run(
            [wasmer, "validate", "--enable-reference-types", str(wasm)]
        )
        ws_comp_code, _, ws_comp_err = run(
            [wasmer, "compile", "--enable-reference-types", str(wasm), "-o", str(ws_out)]
        )

    wasmer_compile_error = first_error_line(ws_comp_err)

    issue = build_issue(
        wat_text=wat_text,
        sha=sha,
        size=size,
        dump=hex_dump(wasm_bytes),
        wabt_version=wabt_version,
        wasmtime_version=wasmtime_version,
        wasmer_version=wasmer_version,
        wasmer_compile_error=wasmer_compile_error,
    )

    out_path = repro_dir / "ISSUE.md"
    out_path.write_text(issue, encoding="utf-8")

    reportable = (
        wabt_code == 0
        and wt_code == 0
        and ws_val_code == 0
        and ws_comp_code != 0
        and "unsupported init expr" in ws_comp_err
    )

    print(f"Wrote {out_path}")
    print("Pre-flight summary:")
    print(f"  wasm-validate: {'accepts' if wabt_code == 0 else 'rejects'}")
    print(f"  wasmtime compile: {'accepts' if wt_code == 0 else 'rejects'}")
    print(f"  wasmer validate: {'accepts' if ws_val_code == 0 else 'rejects'}")
    print(f"  wasmer compile: {'rejects' if ws_comp_code != 0 else 'accepts'}")

    if not reportable:
        print()
        print("Not reportable under current criteria.")
        if wabt_code != 0:
            print(f"  wasm-validate stderr: {wabt_err}")
        if wt_code != 0:
            print(f"  wasmtime stderr: {wt_err}")
        if ws_val_code != 0:
            print(f"  wasmer validate stderr: {ws_val_err}")
        return 2

    print()
    print("REPORTABLE: WABT and Wasmtime accept; Wasmer validates but compile/run reject.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
