(module
  (func (export "f") (result i32)
    block (result f32)
      unreachable
      f32.const 0
    end
    drop
    i32.const 0
  )
)
