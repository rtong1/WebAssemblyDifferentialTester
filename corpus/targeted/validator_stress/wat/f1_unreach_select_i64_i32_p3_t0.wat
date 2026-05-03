(module
  (func (export "f") (result i64)
    i32.const 0
    i32.const 0
    i32.const 0
    unreachable
    select
    drop
    i64.const 0
  )
)
