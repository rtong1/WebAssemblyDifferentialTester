(module
  (func (export "f32_one_div_inf") (result f32)
    (f32.const 1.0)
    (f32.const inf)
    (f32.div)
  )
)
