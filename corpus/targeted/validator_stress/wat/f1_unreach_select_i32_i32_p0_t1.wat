(module
  (func (export "f") (result i32)
    unreachable
    select (result i32)
    drop
    i32.const 0
  )
)
