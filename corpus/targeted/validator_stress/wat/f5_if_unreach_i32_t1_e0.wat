(module
  (func (export "f") (result i32)
    i32.const 1
    if (result i32)
      unreachable
    else
      i32.const 0
    end
  )
)
