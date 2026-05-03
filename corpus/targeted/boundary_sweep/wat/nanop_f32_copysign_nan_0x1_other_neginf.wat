(module
  (func (export "f") (result i32)
    f32.const nan:0x1
    f32.const -inf
    f32.copysign
    i32.reinterpret_f32
  )
)
