(module
  (func (export "f32_nan_div") (result f32)
    (f32.const nan)
    (f32.const 1.0)
    (f32.div)
  )
)
