(module
  (func (export "f") (result i32)
    f64.const -0.0
    i32.trunc_sat_f64_u
  )
)
