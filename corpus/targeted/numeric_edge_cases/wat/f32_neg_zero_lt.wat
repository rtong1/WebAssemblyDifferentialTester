(module
  (func (export "f32_neg_zero_lt") (result i32)
    (f32.const -0.0)
    (f32.const 0.0)
    (f32.lt)
  )
)
