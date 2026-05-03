;; Synthetic replay: saturating truncation semantics
;;
;; i32.trunc_sat_f32_s (non-trapping truncation, MVP extension) was
;; not universally supported early on. Some runtimes would trap,
;; others clamp to INT_MIN/INT_MAX. All conformant runtimes must
;; return the clamped value, not trap.
;;
;; Expected: all runtimes return INT_MAX (2147483647) for inf input,
;; INT_MIN (-2147483648) for -inf, and 0 for NaN.
(module
  (func (export "sat_inf")   (result i32) (i32.trunc_sat_f32_s (f32.const inf)))
  (func (export "sat_ninf")  (result i32) (i32.trunc_sat_f32_s (f32.const -inf)))
  (func (export "sat_nan")   (result i32) (i32.trunc_sat_f32_s (f32.const nan)))
  (func (export "sat_large") (result i32) (i32.trunc_sat_f32_s (f32.const 2147483904.0)))
)