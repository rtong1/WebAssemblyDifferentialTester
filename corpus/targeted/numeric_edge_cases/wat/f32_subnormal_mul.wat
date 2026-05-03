(module
  (func (export "f32_subnormal_mul") (result f32)
    (f32.const 0x00000001)
    (f32.const 2.0)
    (f32.mul)
  )
)
