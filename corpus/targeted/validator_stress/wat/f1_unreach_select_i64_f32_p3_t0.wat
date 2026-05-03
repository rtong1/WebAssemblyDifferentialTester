(module
  (func (export "f") (result i64)
    f32.const 0
    f32.const 0
    f32.const 0
    unreachable
    select
    drop
    i64.const 0
  )
)
