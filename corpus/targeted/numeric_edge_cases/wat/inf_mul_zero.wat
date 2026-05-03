(module
  (func (export "inf_mul_zero") (result f32)
    (f32.const inf)
    (f32.const 0.0)
    (f32.mul)
  )
)
