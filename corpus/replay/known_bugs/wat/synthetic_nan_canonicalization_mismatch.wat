(module
  ;; SYNTHETIC MISMATCH CASE: NaN Canonicalization Backend Divergence
  ;;
  ;; This demonstrates how different Cranelift vs Winch backends
  ;; handle floating-point NaN canonicalization differently.
  ;;
  ;; Expected divergence:
  ;;   - Cranelift may return specific NaN bit pattern
  ;;   - Winch may return canonical NaN
  ;;   - Results should be different if canonicalization differs
  ;;
  ;; NOT a "real" bug found in the wild, but demonstrates framework's
  ;; ability to detect output divergence.

  (func $nan_fmin_result (result f32)
    ;; fmin with NaN operands - backend canonicalization differs
    ;; Cranelift may canonicalize differently than Winch
    f32.const nan
    f32.const 1.0
    f32.min
  )

  (func $nan_fmax_result (result f32)
    ;; fmax with NaN operands - backend canonicalization differs
    f32.const nan
    f32.const 2.0
    f32.max
  )

  (func $nan_arithmetic_chain (result f32)
    ;; Chain of operations to amplify backend differences
    f32.const nan
    f32.const 0.0
    f32.add
    f32.const 1.5
    f32.mul
  )

  (export "fmin_nan" (func $nan_fmin_result))
  (export "fmax_nan" (func $nan_fmax_result))
  (export "arithmetic_chain" (func $nan_arithmetic_chain))
)
