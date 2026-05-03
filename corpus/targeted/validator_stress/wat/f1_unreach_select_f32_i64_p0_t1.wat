(module
  (func (export "f") (result f32)
    unreachable
    select (result f32)
    drop
    f32.const 0
  )
)
