(module
  (func (export "f32_nan_cmp_gt") (result i32)
    (f32.const nan)
    (f32.const 1.0)
    (f32.gt)
  )
)
