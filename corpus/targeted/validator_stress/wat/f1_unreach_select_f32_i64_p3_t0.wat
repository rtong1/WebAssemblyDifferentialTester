(module
  (func (export "f") (result f32)
    i64.const 0
    i64.const 0
    i64.const 0
    unreachable
    select
    drop
    f32.const 0
  )
)
