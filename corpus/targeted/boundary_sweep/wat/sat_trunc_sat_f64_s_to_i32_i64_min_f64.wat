(module
  (func (export "f") (result i32)
    f64.const -0x1p+63
    i32.trunc_sat_f64_s
  )
)
