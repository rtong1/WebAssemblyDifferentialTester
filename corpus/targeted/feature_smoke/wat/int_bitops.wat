(module
  ;; i32 bit manipulation
  (func (export "i32_clz")    (param $x i32) (result i32) (i32.clz    (local.get $x)))
  (func (export "i32_ctz")    (param $x i32) (result i32) (i32.ctz    (local.get $x)))
  (func (export "i32_popcnt") (param $x i32) (result i32) (i32.popcnt (local.get $x)))

  ;; shift amount >= 32 is reduced mod 32 by spec
  (func (export "i32_shl_overflow") (param $x i32) (param $n i32) (result i32)
    (i32.shl (local.get $x) (local.get $n))
  )
  (func (export "i32_shr_u_overflow") (param $x i32) (param $n i32) (result i32)
    (i32.shr_u (local.get $x) (local.get $n))
  )

  ;; i32 rotate
  (func (export "i32_rotl") (param $x i32) (param $n i32) (result i32)
    (i32.rotl (local.get $x) (local.get $n))
  )
  (func (export "i32_rotr") (param $x i32) (param $n i32) (result i32)
    (i32.rotr (local.get $x) (local.get $n))
  )

  ;; i64 popcnt
  (func (export "i64_popcnt") (param $x i64) (result i64)
    (i64.popcnt (local.get $x))
  )
)
