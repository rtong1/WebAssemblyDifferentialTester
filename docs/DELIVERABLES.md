# Project Deliverables

This document maps the project files to the assignment requirements.

| Requirement | Project artifact |
| --- | --- |
| Generate or collect Wasm programs | `corpus/`, `generators/`, `config/corpora.json` |
| Run inputs across multiple runtimes | `src/run_batch.py`, `runners/` |
| Compare outputs, crashes, traps, and errors | `src/analyze_campaign.py`, `src/statistical_report.py` |
| Runtime metrics | `results/summary.json`, `results/metrics.md`, `results/statistical_report.md` |
| Crash or inconsistency logs | `results/campaign.jsonl`, `results/mismatches.json` |
| Minimal reproducing Wasm program | `repros/wasmer_c2feb20dc5567dc1/minimal.wasm` |
| Expected vs observed behavior | `repros/wasmer_c2feb20dc5567dc1/ISSUE.md` |
| Differential testing harness | `src/run_batch.py`, `src/analyze_campaign.py`, `runners/` |
| Public standardized baseline | `corpus/baseline/official_spec_core/` |

## Main Bug Repro

The strongest repro package is:

```text
repros/wasmer_c2feb20dc5567dc1/
```

It contains:

- `minimal.wat`
- `minimal.wasm`
- `ISSUE.md`

The issue describes a Wasmer compile/run inconsistency for a small module using
`global.get` in an element segment initializer.

## Corpus Registry

The runner does not hardcode corpus directories. Active inputs are declared in:

```text
config/corpora.json
```

This makes it clear which corpus groups participate in the default campaign.
