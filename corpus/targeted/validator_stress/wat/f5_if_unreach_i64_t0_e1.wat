(module
  (func (export "f") (result i64)
    i32.const 1
    if (result i64)
      i64.const 0
    else
      unreachable
    end
  )
)
