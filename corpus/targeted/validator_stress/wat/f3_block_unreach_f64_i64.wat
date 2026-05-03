(module
  (func (export "f") (result f64)
    block (result i64)
      unreachable
      i64.const 0
    end
    drop
    f64.const 0
  )
)
