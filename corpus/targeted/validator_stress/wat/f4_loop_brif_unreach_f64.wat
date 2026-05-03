(module
  (func (export "f") (result f64)
    loop (result f64)
      i32.const 0
      br_if 0
      unreachable
    end
  )
)
