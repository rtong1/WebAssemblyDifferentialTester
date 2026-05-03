(module
  (func (export "f64_nan_min") (result f64)
    (f64.const nan)
    (f64.const 1.0)
    (f64.min)
  )
)
