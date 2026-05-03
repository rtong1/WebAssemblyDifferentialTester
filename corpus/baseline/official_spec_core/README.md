# Official Spec Core Baseline Subset

This directory contains a small selected subset of the official WebAssembly
Core spec tests. It is intended as a trusted baseline for harness calibration,
not as the main bug-discovery corpus.

Source:

- Repository: https://github.com/WebAssembly/spec
- Upstream commit: `3db6d663b7dc2258818c2eed7e713a0ea2b42bf7`
- Upstream path: `test/core`
- License: Apache-2.0, copied in `LICENSE`

## Purpose

Use these tests to answer a narrow question before running mutation or fuzzing:

> Can the local toolchain parse and execute a known-good official baseline?

This helps separate harness/tooling problems from real runtime divergence. The
selected files cover constants, integer and float operations, control flow,
calls, local access, types, memory load/store/grow/size/traps, and unreachable
traps.

The subset intentionally avoids newer or feature-heavy scripts that the local
WABT version cannot parse reliably. In this checkout, `memory_size.wast` is used
instead of `memory.wast`, and `local_get.wast` is used instead of `select.wast`.

## Run

```powershell
python scripts/run_official_spec_subset.py
```

The script converts each `.wast` file with `wast2json --enable-all`, then runs
the generated spec JSON with `spectest-interp --enable-all`. Results are written
under `results/official_spec_core/`.

## Mutation Policy

Do not mutate these original `.wast` files in place. Treat them as immutable
calibration inputs. If they are later used for fuzzing, extract or compile
valid modules into a separate seed directory and write mutated outputs to a
separate corpus, with provenance pointing back to the original spec test.
