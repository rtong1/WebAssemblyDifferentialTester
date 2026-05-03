(module
  (func (export "f") (result f32)
    i32.const 1
    if (result f32)
      f32.const 0
    else
      unreachable
    end
  )
)
