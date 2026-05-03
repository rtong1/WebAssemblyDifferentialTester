(module
  (func (export "f") (result i64)
    f32.const nan:0x7fffff
    f64.promote_f32
    i64.reinterpret_f64
  )
)
