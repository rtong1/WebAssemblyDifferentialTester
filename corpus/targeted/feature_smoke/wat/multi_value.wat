(module
  ;; swap two i32 values using multi-value return
  (func (export "swap") (param $a i32) (param $b i32) (result i32 i32)
    (local.get $b)
    (local.get $a)
  )

  ;; min and max simultaneously
  (func (export "minmax") (param $a i32) (param $b i32) (result i32 i32)
    (select (local.get $a) (local.get $b) (i32.le_s (local.get $a) (local.get $b)))
    (select (local.get $b) (local.get $a) (i32.le_s (local.get $a) (local.get $b)))
  )

  ;; call swap and use only the first return value
  (func (export "first_of_swap") (param $a i32) (param $b i32) (result i32)
    (local $ignored i32)
    (call $swap_internal (local.get $a) (local.get $b))
    (local.set $ignored)
  )

  (func $swap_internal (param $a i32) (param $b i32) (result i32 i32)
    (local.get $b)
    (local.get $a)
  )
)
