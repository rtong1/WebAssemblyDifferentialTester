(module
  (func (export "f") (result i32)
    block (result f64)
      unreachable
      f64.const 0
    end
    drop
    i32.const 0
  )
)
