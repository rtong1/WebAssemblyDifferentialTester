(module
  (func (export "f") (result i64)
    f32.const -inf
    i64.trunc_sat_f32_s
  )
)
