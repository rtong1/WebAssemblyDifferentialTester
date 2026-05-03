(module
  (func (export "f32_one_div_zero") (result f32)
    (f32.const 1.0)
    (f32.const 0.0)
    (f32.div)
  )
)
