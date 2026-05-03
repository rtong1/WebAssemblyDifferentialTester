(module
  (func (export "inf_add_one") (result f32)
    (f32.const inf)
    (f32.const 1.0)
    (f32.add)
  )
)
