(module
  (func (export "f") (result i64)
    f32.const 0x1.fffffep+30
    i64.trunc_sat_f32_s
  )
)
