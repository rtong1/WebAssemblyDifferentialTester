;; Synthetic replay: reference types (ref.null, ref.is_null)
;;
;; Reference types proposal extended wasm with externref/funcref.
;; ref.is_null on a ref.null must return 1; on a funcref it returns 0.
;; Some runtimes had validation or execution divergence on these ops.
;;
;; Expected: ref.is_null (ref.null extern) == 1
(module
  (func (export "null_is_null") (result i32)
    (ref.is_null (ref.null extern))
  )

  ;; table of funcrefs — is_null on a valid table slot must be 0
  (func $f (result i32) (i32.const 42))
  (table 1 funcref)
  (elem (i32.const 0) $f)

  (func (export "funcref_not_null") (result i32)
    (ref.is_null (table.get 0 (i32.const 0)))
  )
)