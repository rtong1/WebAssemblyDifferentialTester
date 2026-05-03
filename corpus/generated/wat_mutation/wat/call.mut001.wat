(module
  (func $getAnswer (result i32) i32.const 42)
  (func (export "getAnswerPlus1") (result i32)
    call $getAnswer
    i32.const 2
    i32.add
  )
)
