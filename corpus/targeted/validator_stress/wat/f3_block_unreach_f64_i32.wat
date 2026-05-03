(module
  (func (export "f") (result f64)
    block (result i32)
      unreachable
      i32.const 0
    end
    drop
    f64.const 0
  )
)
