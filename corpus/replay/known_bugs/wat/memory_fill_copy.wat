;; Synthetic replay: bulk memory operations (memory.fill / memory.copy)
;;
;; Bulk memory proposal was finalized in 2021. Early runtimes either
;; didn't support it (validation_error) or produced inconsistent results
;; on overlapping copy ranges.
;;
;; Expected: all runtimes support these and produce identical results.
(module
  (memory 1)

  ;; fill 8 bytes at offset 0 with value 0xAB, then load as i64
  (func (export "fill_and_load") (result i32)
    (memory.fill (i32.const 0) (i32.const 0xAB) (i32.const 4))
    (i32.load (i32.const 0))
  )

  ;; copy 4 bytes from offset 4 to offset 0 (non-overlapping)
  (func (export "copy_and_load") (result i32)
    (i32.store (i32.const 4) (i32.const 0xDEADBEEF))
    (memory.copy (i32.const 0) (i32.const 4) (i32.const 4))
    (i32.load (i32.const 0))
  )
)