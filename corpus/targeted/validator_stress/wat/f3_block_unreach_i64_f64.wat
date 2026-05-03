(module
  (func (export "f") (result i64)
    block (result f64)
      unreachable
      f64.const 0
    end
    drop
    i64.const 0
  )
)
