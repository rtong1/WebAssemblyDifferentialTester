(module
  (func (export "f") (result i64)
    f32.const nan:0x7fffff
    i64.trunc_sat_f32_s
  )
)
