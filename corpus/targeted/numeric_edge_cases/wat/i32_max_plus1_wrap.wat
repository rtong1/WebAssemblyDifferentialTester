(module
  (func (export "i32_max_plus1_wrap") (result i32)
    (i32.const 2147483647)
    (i32.const 1)
    (i32.add)
  )
)
