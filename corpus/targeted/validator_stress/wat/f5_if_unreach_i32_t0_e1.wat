(module
  (func (export "f") (result i32)
    i32.const 1
    if (result i32)
      i32.const 0
    else
      unreachable
    end
  )
)
