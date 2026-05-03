(module
  (func (export "f") (result i64)
    f64.const nan:0x1
    i64.trunc_sat_f64_s
  )
)
