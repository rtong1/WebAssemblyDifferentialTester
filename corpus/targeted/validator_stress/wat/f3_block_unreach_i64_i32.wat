(module
  (func (export "f") (result i64)
    block (result i32)
      unreachable
      i32.const 0
    end
    drop
    i64.const 0
  )
)
