(module
  (func (export "f") (result i64)
    f32.const -nan:0x200000
    f64.promote_f32
    i64.reinterpret_f64
  )
)
