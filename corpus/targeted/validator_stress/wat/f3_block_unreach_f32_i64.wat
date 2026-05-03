(module
  (func (export "f") (result f32)
    block (result i64)
      unreachable
      i64.const 0
    end
    drop
    f32.const 0
  )
)
