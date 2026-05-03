(module
  (func (export "f32_subnormal_add") (result f32)
    (f32.const 0x00000001)
    (f32.const 0x00000001)
    (f32.add)
  )
)
