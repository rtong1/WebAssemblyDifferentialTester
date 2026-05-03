(module
  (func (export "f") (result i32)
    f32.const nan
    i32.trunc_sat_f32_s
  )
)
