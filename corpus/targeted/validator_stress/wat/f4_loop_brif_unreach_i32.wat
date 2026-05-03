(module
  (func (export "f") (result i32)
    loop (result i32)
      i32.const 0
      br_if 0
      unreachable
    end
  )
)
