# 06 · 孤儿过继撕裂（ORPHAN_SPLIT）

三套夹具，每套含 `场景.json`（建户/动作/口径）与 `期望.json`（核证真值）。

- `closure_hash_exit/`：父 pP 携三子 pX/pY/pZ 退出；退出账写 `orphan_closure_hash`，
  闭包哈希短码 `5a55e57c9bb4`，覆盖比 1.0，双臂皆齐。
- `child_relink_evt/`：同票为每个子追加 `orph-` 重挂事件（orph_relink 流），
  字段 child_pid/old_ppid/new_ppid/seq，按子号排序；缺事件父退灯不亮。
- `orphan_none/`：无子父退对照，原子集为空，直接过、覆盖比 1.0、零事件。

覆盖比分母恒取父退出瞬间的原子快照，事后再 fork 的孩子不计入。
`assert_reparent_atomic.py` 会回算闭包哈希并与 `closure_hash_exit/期望.json` 互证。
