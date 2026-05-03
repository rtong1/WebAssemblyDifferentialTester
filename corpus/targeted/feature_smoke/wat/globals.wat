(module
  (global $counter (mut i32) (i32.const 0))

  ;; increment global and return new value
  (func (export "inc") (result i32)
    (global.set $counter (i32.add (global.get $counter) (i32.const 1)))
    (global.get $counter)
  )

  ;; add n to counter and return
  (func (export "add_n") (param $n i32) (result i32)
    (global.set $counter (i32.add (global.get $counter) (local.get $n)))
    (global.get $counter)
  )

  ;; reset and return old value
  (func (export "reset") (result i32)
    (local $old i32)
    (local.set $old (global.get $counter))
    (global.set $counter (i32.const 0))
    (local.get $old)
  )
)
