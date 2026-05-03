(module
  ;; i64 arithmetic
  (func (export "i64_add") (param $a i64) (param $b i64) (result i64)
    (i64.add (local.get $a) (local.get $b))
  )
  (func (export "i64_mul") (param $a i64) (param $b i64) (result i64)
    (i64.mul (local.get $a) (local.get $b))
  )
  ;; large constant arithmetic
  (func (export "i64_large") (result i64)
    (i64.mul (i64.const 1000000000) (i64.const 1000000000))
  )

  ;; i64 <-> i32 conversions
  (func (export "i32_to_i64s") (param $x i32) (result i64)
    (i64.extend_i32_s (local.get $x))
  )
  (func (export "i32_to_i64u") (param $x i32) (result i64)
    (i64.extend_i32_u (local.get $x))
  )
  ;; wrap i64 to i32
  (func (export "i64_wrap") (param $x i64) (result i32)
    (i32.wrap_i64 (local.get $x))
  )
)
