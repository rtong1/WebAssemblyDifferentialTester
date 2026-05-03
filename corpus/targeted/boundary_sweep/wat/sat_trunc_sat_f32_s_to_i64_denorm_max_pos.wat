(module
  (func (export "f") (result i64)
    f32.const 0x0.fffffep-126
    i64.trunc_sat_f32_s
  )
)
