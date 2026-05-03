(module
  (func (export "f") (result f32)
    i32.const 0
    i32.const 0
    i32.const 0
    unreachable
    select (result f32)
    drop
    f32.const 0
  )
)
