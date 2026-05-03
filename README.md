# WebAssembly Differential Testing Framework

This project tests whether independent WebAssembly runtimes behave
consistently on the same Wasm inputs. The harness runs modules across
Wasmtime, Wasmer, Chrome/V8, and Firefox/SpiderMonkey, records runtime
behavior, normalizes superficial output differences, and reports mismatches.

## Repository Layout

```text
config/         Corpus registry used by the runner
corpus/         Seed, targeted, generated, fuzz, public, and replay inputs
generators/     Corpus generation scripts
minimizer/      Best-effort reducer for mismatching modules
runners/        Browser runtime adapters and shared harness code
scripts/        Utility scripts for spec baseline and issue packaging
src/            Batch runner, analyzer, dashboard, and reports
repros/         Minimal bug repro packages
results/        Campaign output snapshots
docs/           Deliverable notes and testing strategy
```

The active corpus list lives in `config/corpora.json`. This keeps corpus
organization separate from runner logic.

## Corpus Groups

- `corpus/baseline/official_spec_core/`: selected public WebAssembly spec tests
- `corpus/seeds/basic/`: small handwritten seed modules
- `corpus/targeted/`: trap, numeric, boundary, feature, and validator-stress tests
- `corpus/generated/`: compiler, WAT mutation, byte mutation, and section mutation outputs
- `corpus/fuzz/wasm_smith/`: wasm-tools smith fuzz modules
- `corpus/public/examples/`: small public/example modules
- `corpus/replay/known_bugs/`: synthetic and known-bug replay modules

`corpus/fuzz/wasm_smith/no_entry_wasm/` stores generated modules without
callable exports. They are kept for future compile-only testing but excluded
from the default invocation campaign.

## Main Commands

Run the differential campaign:

```bash
python src/run_batch.py --timeout 2 --workers 4
```

Analyze campaign results:

```bash
python src/analyze_campaign.py
python src/statistical_report.py
python src/build_dashboard.py
```

Run the official spec baseline subset:

```bash
python scripts/run_official_spec_subset.py
```

Package the Wasmer repro issue:

```bash
python scripts/package_issue.py --repro repros/wasmer_c2feb20dc5567dc1/
```

## Current Repro

The strongest discovered issue is packaged in
`repros/wasmer_c2feb20dc5567dc1/`. It contains a minimized Wasm module and a
GitHub-issue-ready `ISSUE.md` describing the observed Wasmer compile/run
inconsistency.

## Notes

After the corpus restructure, rerun the campaign before treating files in
`results/` as current metrics.
