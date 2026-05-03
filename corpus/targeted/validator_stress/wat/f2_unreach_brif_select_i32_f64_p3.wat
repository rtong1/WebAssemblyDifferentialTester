(module
  (func (export "f") (result i32)
    f64.const 0
    f64.const 0
    f64.const 0
    unreachable
    br_if 0
    select
    drop
    i32.const 0
  )
)
