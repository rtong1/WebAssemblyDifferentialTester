(module
  (func (export "f") (result i32)
    block (result i64)
      unreachable
      i64.const 0
    end
    drop
    i32.const 0
  )
)
