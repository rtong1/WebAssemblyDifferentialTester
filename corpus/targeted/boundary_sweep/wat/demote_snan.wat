(module
  (func (export "f") (result i32)
    f64.const nan:0x1
    f32.demote_f64
    i32.reinterpret_f32
  )
)
