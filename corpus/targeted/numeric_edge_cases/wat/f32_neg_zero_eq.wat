(module
  (func (export "f32_neg_zero_eq") (result i32)
    (f32.const -0.0)
    (f32.const 0.0)
    (f32.eq)
  )
)
