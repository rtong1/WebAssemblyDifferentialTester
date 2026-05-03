(module
  (func (export "f") (result i32)
    f64.const 0
    f64.const 0
    f64.const 0
    unreachable
    select (result i32)
    drop
    i32.const 0
  )
)
