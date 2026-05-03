# Testing Strategy

The project uses three layers of input data.

## Baseline

Path: `corpus/baseline/official_spec_core/`

The official spec subset is used to check that WABT/spec-test tooling works.
It is not the main bug-discovery corpus and should not be mutated in place.

## Active Differential Corpus

The active corpus is declared in `config/corpora.json` and grouped by intent:

- `corpus/seeds/basic/`
- `corpus/targeted/feature_smoke/`
- `corpus/targeted/numeric_edge_cases/`
- `corpus/targeted/boundary_sweep/`
- `corpus/targeted/validator_stress/`
- `corpus/generated/compiler/`
- `corpus/generated/wat_mutation/`
- `corpus/generated/byte_mutation/`
- `corpus/generated/section_mutation/`
- `corpus/fuzz/wasm_smith/`
- `corpus/public/examples/`
- `corpus/replay/known_bugs/`

`src/run_batch.py` reads this registry instead of hardcoding corpus paths.

## Fuzzing and Mutation

- Byte mutation stresses binary robustness but often produces invalid modules.
- WAT mutation keeps structure clearer and is better for executable tests.
- Section mutation targets parser and validator boundaries.
- Validator-stress modules use unreachable/dead-code structures to exercise
  validation and compiler frontend behavior.
- wasm-smith provides broad structure-aware fuzzing. Only modules with callable
  exports are active by default; no-entry modules are kept under
  `corpus/fuzz/wasm_smith/no_entry_wasm/` for future compile-only testing.
