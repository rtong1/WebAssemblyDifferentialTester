(module
  (func (export "inf_div_inf") (result f32)
    (f32.const inf)
    (f32.const inf)
    (f32.div)
  )
)
