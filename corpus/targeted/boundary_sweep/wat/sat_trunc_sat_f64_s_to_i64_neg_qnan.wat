(module
  (func (export "f") (result i64)
    f64.const -nan:0x4000000000000
    i64.trunc_sat_f64_s
  )
)
