(module
  (func (export "f") (result f64)
    unreachable
    select
    drop
    f64.const 0
  )
)
