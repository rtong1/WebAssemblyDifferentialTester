(module
  (func (export "f") (result i64)
    f32.const 0
    f32.const 0
    f32.const 0
    unreachable
    select (result i64)
    drop
    i64.const 0
  )
)
