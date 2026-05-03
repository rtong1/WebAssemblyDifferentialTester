(module
  (type $i32_to_i32 (func (param i32) (result i32)))

  (func $double (param $x i32) (result i32) (i32.mul (local.get $x) (i32.const 2)))
  (func $square (param $x i32) (result i32) (i32.mul (local.get $x) (local.get $x)))
  (func $negate (param $x i32) (result i32) (i32.sub (i32.const 0) (local.get $x)))

  (table 3 funcref)
  (elem (i32.const 0) $double $square $negate)

  ;; call fn at table index idx with arg x
  (func (export "call_indirect") (param $idx i32) (param $x i32) (result i32)
    (call_indirect (type $i32_to_i32) (local.get $x) (local.get $idx))
  )
)
