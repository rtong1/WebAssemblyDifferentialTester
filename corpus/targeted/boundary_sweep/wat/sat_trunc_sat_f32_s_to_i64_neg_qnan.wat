(module
  (func (export "f") (result i64)
    f32.const -nan:0x200000
    i64.trunc_sat_f32_s
  )
)
