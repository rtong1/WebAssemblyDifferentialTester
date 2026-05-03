(module
  ;; f32 arithmetic chain: (a + b) * (a - b) / (a * b)
  (func (export "f32_arith") (param $a f32) (param $b f32) (result f32)
    (f32.div
      (f32.mul
        (f32.add (local.get $a) (local.get $b))
        (f32.sub (local.get $a) (local.get $b))
      )
      (f32.mul (local.get $a) (local.get $b))
    )
  )

  ;; f64 sqrt and ceil
  (func (export "f64_sqrt_ceil") (param $x f64) (result f64)
    (f64.ceil (f64.sqrt (local.get $x)))
  )

  ;; f32 min/max (NaN-propagating per spec)
  (func (export "f32_min") (param $a f32) (param $b f32) (result f32)
    (f32.min (local.get $a) (local.get $b))
  )
  (func (export "f32_max") (param $a f32) (param $b f32) (result f32)
    (f32.max (local.get $a) (local.get $b))
  )

  ;; f32 nearest (banker's rounding)
  (func (export "f32_nearest") (param $x f32) (result f32)
    (f32.nearest (local.get $x))
  )
)
