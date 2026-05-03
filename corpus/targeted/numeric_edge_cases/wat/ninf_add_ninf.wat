(module
  (func (export "ninf_add_ninf") (result f32)
    (f32.const -inf)
    (f32.const -inf)
    (f32.add)
  )
)
