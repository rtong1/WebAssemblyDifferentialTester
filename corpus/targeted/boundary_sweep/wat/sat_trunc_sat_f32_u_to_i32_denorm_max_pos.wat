(module
  (func (export "f") (result i32)
    f32.const 0x0.fffffep-126
    i32.trunc_sat_f32_u
  )
)
