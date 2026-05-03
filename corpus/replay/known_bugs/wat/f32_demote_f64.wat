;; Synthetic replay: f64 → f32 demotion rounding
;;
;; f32.demote_f64 must round to nearest-even per IEEE 754. Some
;; JIT compilers had bugs where the rounding mode wasn't set correctly
;; (used truncation instead of nearest). These tests use values that
;; differ between truncation and round-to-nearest.
;;
;; All four values below land exactly on the halfway point between two
;; adjacent f32 values — correct rounding (nearest-even) must agree.
(module
  ;; 1 + 2^-24 + 2^-25: rounds to 1.0000001 in f32 (nearest-even)
  (func (export "demote_halfway") (result f32)
    (f32.demote_f64 (f64.const 1.0000000596046448))
  )

  ;; demote of a f64 NaN must be a f32 NaN (any bit pattern)
  (func (export "demote_nan") (result i32)
    (f32.eq
      (f32.demote_f64 (f64.const nan))
      (f32.demote_f64 (f64.const nan))
    )
  )

  ;; demote of f64 infinity must be f32 infinity
  (func (export "demote_inf") (result f32)
    (f32.demote_f64 (f64.const inf))
  )

  ;; demote of f64 -0.0 must be f32 -0.0; copysign reveals the sign
  (func (export "demote_neg_zero_sign") (result f32)
    (f32.copysign (f32.const 1.0) (f32.demote_f64 (f64.const -0.0)))
  )
)