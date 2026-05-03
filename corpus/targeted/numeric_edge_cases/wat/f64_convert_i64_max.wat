(module
  (func (export "f64_convert_i64_max") (result f64)
    (i64.const 9223372036854775807)
    (f64.convert_i64_s)
  )
)
