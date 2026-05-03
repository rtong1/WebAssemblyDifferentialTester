;; Synthetic module: attempts to grow memory by 65536 pages (4GB).
;; Spec says memory.grow returns -1 on failure — all compliant runtimes
;; should return -1 (ok status), not crash. This validates that our
;; crash-exit-code detection doesn't fire on expected memory failures.
(module
  (memory 0)
  (func (export "try_oom") (result i32)
    ;; request 65536 pages = 4GB — far beyond typical limits
    (memory.grow (i32.const 65536))
  )
)