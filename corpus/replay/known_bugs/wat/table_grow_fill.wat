;; Synthetic replay: table.grow and table.fill (bulk memory + ref types)
;;
;; table.grow returns previous size on success or -1 on failure.
;; table.fill sets a range of table entries to a given reference.
;; Early runtimes diverged on: return value of table.grow, behavior
;; when fill extends beyond current size (should trap), and whether
;; table.size reflects growth immediately.
;;
;; Expected: table.grow(1) returns 1 (previous size was 1); new size is 2.
(module
  (table 1 4 funcref)   ;; initial=1, max=4

  (func $dummy (result i32) (i32.const 0))

  ;; grow by 1, return old size
  (func (export "grow_one") (result i32)
    (table.grow 0 (ref.null func) (i32.const 1))
  )

  ;; size after two grows
  (func (export "size_after_grow") (result i32)
    (drop (table.grow 0 (ref.null func) (i32.const 1)))
    (table.size 0)
  )

  ;; grow beyond max returns -1
  (func (export "grow_past_max") (result i32)
    (table.grow 0 (ref.null func) (i32.const 100))
  )
)