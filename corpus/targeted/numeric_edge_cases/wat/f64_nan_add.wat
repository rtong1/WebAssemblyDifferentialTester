(module
  (func (export "f64_nan_add") (result f64)
    (f64.const nan)
    (f64.const 1.0)
    (f64.add)
  )
)
