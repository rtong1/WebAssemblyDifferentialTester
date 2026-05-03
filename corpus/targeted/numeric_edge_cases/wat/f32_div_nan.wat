(module
  (func (export "f32_div_nan") (result f32)
    (f32.const 1.0)
    (f32.const nan)
    (f32.div)
  )
)
