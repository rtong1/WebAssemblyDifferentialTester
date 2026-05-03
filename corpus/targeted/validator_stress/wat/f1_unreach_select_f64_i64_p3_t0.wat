(module
  (func (export "f") (result f64)
    i64.const 0
    i64.const 0
    i64.const 0
    unreachable
    select
    drop
    f64.const 0
  )
)
