(module
  (func (export "f64_inf_sub_inf") (result f64)
    (f64.const inf)
    (f64.const inf)
    (f64.sub)
  )
)
