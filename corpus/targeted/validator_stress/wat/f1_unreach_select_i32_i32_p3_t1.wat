(module
  (func (export "f") (result i32)
    i32.const 0
    i32.const 0
    i32.const 0
    unreachable
    select (result i32)
    drop
    i32.const 0
  )
)
