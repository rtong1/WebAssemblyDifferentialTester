(module
  (func (export "f") (result i32)
    i64.const 0
    i64.const 0
    i64.const 0
    unreachable
    select (result i32)
    drop
    i32.const 0
  )
)
