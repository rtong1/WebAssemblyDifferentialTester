(module
  (func (export "f") (result f64)
    f32.const 0
    f32.const 0
    f32.const 0
    unreachable
    select
    drop
    f64.const 0
  )
)
