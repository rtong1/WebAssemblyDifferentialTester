(module
  ;; i32.trunc_f32_s: truncate f32 to signed i32 (traps on overflow/NaN)
  ;; valid range only, to avoid trapping across runtimes
  (func (export "trunc_f32_pos") (result i32)
    (i32.trunc_f32_s (f32.const 3.9))    ;; → 3
  )
  (func (export "trunc_f32_neg") (result i32)
    (i32.trunc_f32_s (f32.const -3.9))   ;; → -3
  )

  ;; i64.trunc_f64_u: truncate f64 to unsigned i64
  (func (export "trunc_f64_u") (result i64)
    (i64.trunc_f64_u (f64.const 1e15))   ;; → 1000000000000000
  )

  ;; f32 → i32 round-trip via reinterpret
  (func (export "reinterpret_rt") (param $x f32) (result f32)
    (f32.reinterpret_i32 (i32.reinterpret_f32 (local.get $x)))
  )

  ;; i32 sign extension (extend8_s)
  (func (export "extend8") (param $x i32) (result i32)
    (i32.extend8_s (local.get $x))
  )
)
