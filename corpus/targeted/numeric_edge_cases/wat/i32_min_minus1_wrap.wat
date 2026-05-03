(module
  (func (export "i32_min_minus1_wrap") (result i32)
    (i32.const -2147483648)
    (i32.const 1)
    (i32.sub)
  )
)
