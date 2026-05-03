(module
  (func (export "f") (result i32)
    f64.const nan
    f32.demote_f64
    i32.reinterpret_f32
  )
)
