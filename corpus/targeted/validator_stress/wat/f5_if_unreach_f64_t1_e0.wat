(module
  (func (export "f") (result f64)
    i32.const 1
    if (result f64)
      unreachable
    else
      f64.const 0
    end
  )
)
