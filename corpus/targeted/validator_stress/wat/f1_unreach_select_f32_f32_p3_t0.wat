(module
  (func (export "f") (result f32)
    f32.const 0
    f32.const 0
    f32.const 0
    unreachable
    select
    drop
    f32.const 0
  )
)
