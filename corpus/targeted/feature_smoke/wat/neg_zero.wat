(module
  ;; -0.0 == 0.0 by spec (returns 1)
  (func (export "neg_zero_eq") (result i32)
    (f32.eq (f32.neg (f32.const 0.0)) (f32.const 0.0))
  )

  ;; -0.0 + 0.0 = +0.0 (per IEEE 754 round-to-nearest)
  (func (export "neg_zero_add") (result f32)
    (f32.add (f32.neg (f32.const 0.0)) (f32.const 0.0))
  )

  ;; 1.0 / -0.0 = -inf
  (func (export "div_neg_zero") (result f32)
    (f32.div (f32.const 1.0) (f32.neg (f32.const 0.0)))
  )

  ;; f32 abs of -0.0 = +0.0
  (func (export "abs_neg_zero") (result f32)
    (f32.abs (f32.neg (f32.const 0.0)))
  )

  ;; copysign: copy sign of -0.0 onto 1.0 → -1.0
  (func (export "copysign_neg") (result f32)
    (f32.copysign (f32.const 1.0) (f32.neg (f32.const 0.0)))
  )
)
