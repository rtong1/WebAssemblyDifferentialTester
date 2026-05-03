(module
  (func (export "f") (result f32)
    block (result f64)
      unreachable
      f64.const 0
    end
    drop
    f32.const 0
  )
)
