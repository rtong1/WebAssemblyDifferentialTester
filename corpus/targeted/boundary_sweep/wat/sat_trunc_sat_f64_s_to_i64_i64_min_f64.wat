(module
  (func (export "f") (result i64)
    f64.const -0x1p+63
    i64.trunc_sat_f64_s
  )
)
