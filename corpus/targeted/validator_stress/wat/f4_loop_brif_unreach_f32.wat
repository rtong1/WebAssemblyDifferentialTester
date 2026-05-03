(module
  (func (export "f") (result f32)
    loop (result f32)
      i32.const 0
      br_if 0
      unreachable
    end
  )
)
