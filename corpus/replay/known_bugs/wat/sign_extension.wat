;; Synthetic replay: sign extension operators (i32.extend8_s etc.)
;;
;; Sign extension ops were a proposal that landed in MVP+. Some runtimes
;; (especially older wasmer versions) rejected these as unknown opcodes.
;; All conformant runtimes must now accept and correctly sign-extend.
;;
;; Expected: deterministic sign extension matching C-style sign extension.
(module
  ;; extend8: sign extend from bit 7
  (func (export "ext8_pos")  (result i32) (i32.extend8_s  (i32.const 0x7F)))   ;; 127
  (func (export "ext8_neg")  (result i32) (i32.extend8_s  (i32.const 0x80)))   ;; -128
  (func (export "ext16_neg") (result i32) (i32.extend16_s (i32.const 0x8000))) ;; -32768

  ;; i64 sign extension from i32
  (func (export "ext32_neg") (result i64) (i64.extend32_s (i64.const 0x80000000))) ;; -2147483648

  ;; chain: extend then arithmetic
  (func (export "ext8_add")  (result i32)
    (i32.add
      (i32.extend8_s (i32.const 0xFF))  ;; -1
      (i32.const 1)
    )
  )
)