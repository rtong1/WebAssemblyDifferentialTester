(module
  (func (export "f") (result f32)
    block (result i32)
      unreachable
      i32.const 0
    end
    drop
    f32.const 0
  )
)
