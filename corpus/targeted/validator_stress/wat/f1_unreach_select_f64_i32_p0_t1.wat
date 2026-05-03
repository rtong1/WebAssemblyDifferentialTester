(module
  (func (export "f") (result f64)
    unreachable
    select (result f64)
    drop
    f64.const 0
  )
)
