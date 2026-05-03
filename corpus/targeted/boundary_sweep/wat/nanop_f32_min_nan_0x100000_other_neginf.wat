(module
  (func (export "f") (result i32)
    f32.const nan:0x100000
    f32.const -inf
    f32.min
    i32.reinterpret_f32
  )
)
