(module
  (func (export "f") (result i32)
    f64.const -nan:0x4000000000000
    i32.trunc_sat_f64_s
  )
)
