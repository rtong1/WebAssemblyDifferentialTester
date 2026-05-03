(module
  (func (export "f") (result f64)
    f64.const 0
    f64.const 0
    f64.const 0
    unreachable
    select (result f64)
    drop
    f64.const 0
  )
)
