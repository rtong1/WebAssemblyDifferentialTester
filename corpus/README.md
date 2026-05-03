# Corpus Layout

The corpus is grouped by test intent rather than by generation date.

```text
corpus/
  baseline/
    official_spec_core/        Public WebAssembly spec-test subset

  seeds/
    basic/                     Small handwritten success/trap seeds

  targeted/
    feature_smoke/             Self-written feature smoke tests
    numeric_edge_cases/        Numeric and floating-point edge cases
    boundary_sweep/            NaN payload and conversion boundary sweeps
    validator_stress/          Dead-code/frontend validation stress tests

  generated/
    compiler/                  Compiler-generated modules
    wat_mutation/              WAT-level mutations
    byte_mutation/             Byte-level mutations
    section_mutation/          Section-aware binary mutations

  fuzz/
    wasm_smith/                wasm-tools smith generated modules

  public/
    examples/                  Small public/example modules

  replay/
    known_bugs/                Synthetic and known-bug replay modules
```

`config/corpora.json` defines which corpus directories are active for
`src/run_batch.py`. The default campaign includes only invokable
`wasm_smith/wasm` modules. Generated smith modules without callable exports are
kept under `wasm_smith/no_entry_wasm` for future compile-only testing and are
not part of the default invocation campaign.

Boundary-sweep modules expose floating-point behavior as integer bit patterns,
so browser and CLI runtimes can be compared without losing NaN payloads through
string formatting. Validator-stress modules use dead-code and polymorphic-stack
patterns to exercise validator/front-end behavior rather than normal execution.
