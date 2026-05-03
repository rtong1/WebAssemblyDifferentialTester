(module
  (func (export "f32_nan_cmp_le") (result i32)
    (f32.const nan)
    (f32.const 1.0)
    (f32.le)
  )
)
