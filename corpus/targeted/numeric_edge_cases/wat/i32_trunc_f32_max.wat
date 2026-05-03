(module
  (func (export "i32_trunc_f32_max") (result i32)
    (f32.const 2147483520.0)
    (i32.trunc_f32_s)
  )
)
