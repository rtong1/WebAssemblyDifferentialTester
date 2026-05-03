(module
  (func (export "f") (result i32)
    f32.const -nan:0x200000
    i32.trunc_sat_f32_u
  )
)
