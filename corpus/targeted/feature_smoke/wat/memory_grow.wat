(module
  (memory 1 4)  ;; start: 1 page (64KB), max: 4 pages

  ;; return current memory size in pages
  (func (export "mem_size") (result i32)
    (memory.size)
  )

  ;; grow by n pages, return previous size (-1 on failure)
  (func (export "mem_grow") (param $n i32) (result i32)
    (memory.grow (local.get $n))
  )

  ;; grow by 1, then return new size
  (func (export "grow_and_size") (result i32)
    (drop (memory.grow (i32.const 1)))
    (memory.size)
  )

  ;; store and load round-trip
  (func (export "store_load") (param $val i32) (result i32)
    (i32.store (i32.const 0) (local.get $val))
    (i32.load (i32.const 0))
  )
)
