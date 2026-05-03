(module
  ;; iterative fibonacci
  (func (export "fib_iter") (param $n i32) (result i32)
    (local $a i32) (local $b i32) (local $tmp i32) (local $i i32)
    (local.set $a (i32.const 0))
    (local.set $b (i32.const 1))
    (local.set $i (i32.const 0))
    (block $break
      (loop $loop
        (br_if $break (i32.ge_u (local.get $i) (local.get $n)))
        (local.set $tmp (local.get $b))
        (local.set $b (i32.add (local.get $a) (local.get $b)))
        (local.set $a (local.get $tmp))
        (local.set $i (i32.add (local.get $i) (i32.const 1)))
        (br $loop)
      )
    )
    (local.get $a)
  )

  ;; select instruction (ternary)
  (func (export "select_test") (param $cond i32) (result i32)
    (select (i32.const 42) (i32.const 99) (local.get $cond))
  )

  ;; br_table dispatch
  (func (export "br_table") (param $x i32) (result i32)
    (block $b2
      (block $b1
        (block $b0
          (br_table $b0 $b1 $b2 (local.get $x))
        )
        (return (i32.const 100))
      )
      (return (i32.const 200))
    )
    (i32.const 300)
  )
)
