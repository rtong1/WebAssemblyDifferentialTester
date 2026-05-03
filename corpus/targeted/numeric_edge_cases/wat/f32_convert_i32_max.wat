(module
  (func (export "f32_convert_i32_max") (result f32)
    (i32.const 2147483647)
    (f32.convert_i32_s)
  )
)
