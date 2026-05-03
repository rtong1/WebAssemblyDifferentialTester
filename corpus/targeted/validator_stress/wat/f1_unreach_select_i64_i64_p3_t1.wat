(module
  (func (export "f") (result i64)
    i64.const 0
    i64.const 0
    i64.const 0
    unreachable
    select (result i64)
    drop
    i64.const 0
  )
)
