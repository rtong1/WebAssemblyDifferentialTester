(module
  (func (export "inf_sub_inf") (result f32)
    (f32.const inf)
    (f32.const inf)
    (f32.sub)
  )
)
