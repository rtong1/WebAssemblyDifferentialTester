(module
  (func (export "f") (result i32)
    f64.const nan:0x1
    i32.trunc_sat_f64_u
  )
)
