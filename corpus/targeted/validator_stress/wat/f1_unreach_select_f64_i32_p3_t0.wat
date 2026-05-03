(module
  (func (export "f") (result f64)
    i32.const 0
    i32.const 0
    i32.const 0
    unreachable
    select
    drop
    f64.const 0
  )
)
