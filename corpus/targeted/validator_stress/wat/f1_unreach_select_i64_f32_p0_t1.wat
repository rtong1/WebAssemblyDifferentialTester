(module
  (func (export "f") (result i64)
    unreachable
    select (result i64)
    drop
    i64.const 0
  )
)
