(module
  (func (export "f") (result i64)
    f32.const 0x1p-149
    i64.trunc_sat_f32_s
  )
)
