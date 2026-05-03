(module
  (func (export "f") (result i32)
    f32.const -0x1.000002p+31
    i32.trunc_sat_f32_s
  )
)
