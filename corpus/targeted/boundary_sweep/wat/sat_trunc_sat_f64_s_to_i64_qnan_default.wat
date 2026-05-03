(module
  (func (export "f") (result i64)
    f64.const nan
    i64.trunc_sat_f64_s
  )
)
