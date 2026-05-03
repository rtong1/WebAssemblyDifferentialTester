(module
  (func (export "f") (result i64)
    loop (result i64)
      i32.const 0
      br_if 0
      unreachable
    end
  )
)
