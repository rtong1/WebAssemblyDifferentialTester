(module
  (func (export "f") (result i32)
    f32.const -nan:0x200000
    f32.const -0.0
    f32.copysign
    i32.reinterpret_f32
  )
)
