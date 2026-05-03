# Wasmer compile/run rejects spec-compliant `global.get` element init expression

## Summary

Wasmer's compiler/runtime path rejects a 29-byte WebAssembly module that is
accepted by WABT and Wasmtime. The module uses `global.get` as a constant
element expression inside a declarative element segment.

This is not a Wasmer parser/validator rejection: `wasmer validate
--enable-reference-types` accepts the module. The failure happens when Wasmer
translates/compiles the module for `compile` or `run`.

Confirmed affected versions:

- Wasmer 7.0.1
- Wasmer 7.1.0

## Minimal WAT

```wat
(module
  (import "env" "g" (global funcref))
  (elem declare funcref (global.get 0))
)
```

This source compiles to the 29-byte `minimal.wasm` included in this repro.

## Reproduction

```bash
# Build the repro.
wat2wasm minimal.wat -o minimal.wasm

# WABT accepts the module.
wasm-validate --enable-all minimal.wasm

# Wasmtime accepts/compiles the module.
wasmtime compile minimal.wasm -o minimal.wasmtime.cwasm

# Wasmer validation accepts the module.
wasmer validate --enable-reference-types minimal.wasm

# Wasmer compile rejects the same module.
wasmer compile --enable-reference-types minimal.wasm -o minimal.wasmu

# Wasmer run rejects through the same compile/translation path.
wasmer run --enable-reference-types minimal.wasm --invoke __none__
```

Expected Wasmer behavior: the module should compile successfully, or at least
not fail during translation with an unsupported init expression error.

Observed Wasmer behavior:

```text
error: Unable to compile "minimal.wasm"
1: compile error: Wasm(Unsupported("unsupported init expr in element section: GlobalGet { global_index: 0 }"))
```

For `wasmer compile`:

```text
error: failed to compile `minimal.wasm`
1: WebAssembly translation error: Unsupported feature: unsupported init expr in element section: GlobalGet { global_index: 0 }
```

## Cross-runtime Behavior

| Runtime / tool | Version tested | Behavior |
| --- | --- | --- |
| `wasm-validate` | WABT 1.0.39 | Accepts |
| `wasmtime compile` | Wasmtime 42.0.1 | Accepts |
| `wasmer validate --enable-reference-types` | Wasmer 7.0.1 | Accepts |
| `wasmer compile/run --enable-reference-types` | Wasmer 7.0.1 | Rejects during compile/translation |
| `wasmer validate --enable-reference-types` | Wasmer 7.1.0 | Accepts |
| `wasmer compile/run --enable-reference-types` | Wasmer 7.1.0 | Rejects during compile/translation |

Note: `wasmtime run minimal.wasm` is not the right acceptance check here because
the module imports `env.g` and no host import is provided. `wasmtime compile`
or API-level validation is the relevant comparison.

## Spec Reference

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

## Module Details

- SHA-256: `c2feb20dc5567dc177ea440fa26cc2f479a1f522ae51230f1ff651b7e254c012`
- Size: 29 bytes

### Hex Dump

```text
00000000  00 61 73 6d 01 00 00 00 02 0a 01 03 65 6e 76 01   |.asm........env.|
00000010  67 03 70 00 09 07 01 07 70 01 23 00 0b            |g.p.....p.#..|
```

## Discovery Method

Found via differential testing. A generated corpus was checked across WABT,
Wasmtime, and Wasmer. This module was minimized from candidates where WABT and
Wasmtime accepted the module while Wasmer failed with `unsupported init expr`
for `global.get` in an element segment.

---

Reported via the WASM Differential Tester project.
