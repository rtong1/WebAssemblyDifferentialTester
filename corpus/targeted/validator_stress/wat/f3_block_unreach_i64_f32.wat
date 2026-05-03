(module
  (func (export "f") (result i64)
    block (result f32)
      unreachable
      f32.const 0
    end
    drop
    i64.const 0
  )
)
