# Reapbay · 收尸湾

系统与底层 · 操作系统/内核子系统模拟：进程树 → 信号投递 → 退出落账 → 僵尸收割 / 孤儿过继 → 收尸验互证。

- 前端 http://127.0.0.1:7300
- 接口 http://127.0.0.1:12300

## 空桩 06 · 孤儿过继撕裂（ORPHAN_SPLIT）

正确性死口径：父退出生效时其原子集必须全部改挂完成，或留下可核的未齐事件；
父退绿灯与「子仍指向已退父且无事件」并存即错。

- 父退出提交与全部改挂写同票同成败（`BEGIN IMMEDIATE` 单事务），父态灯最后翻；
- 退出账闭包哈希写入臂（`orphan_closure_hash`，sha256 短码 12 位入核证）与子边重挂
  事件表臂（`orph_relink` 流，事件号 `orph-` 前缀，字段 child_pid/old_ppid/new_ppid/seq，
  按子号排序）双臂互斥同票，缺一则父退灯不亮，哈希对不上整票撤回；
- 父退窗口内/撕裂态的外部改挂抢锁失败闭（ORPHAN_SPLIT 顶回）；半截回滚后孩子仍指旧父；
- 覆盖比 = 已改挂子 / 父退出瞬间原子快照数，事后 fork 不计入；无子父退（orphan_none）直接过。

接口：

| 口 | 用途 |
| --- | --- |
| `POST /orphan/exit` | 父退出闸（同票哈希+改挂+事件+父态灯） |
| `POST /orphan/relink` | 外部改挂抢锁口（窗口内/撕裂态顶回） |
| `POST /orphan/tear` | 撕裂手法：抹哈希/抹事件/裸翻灯/砍半 |
| `GET /orphan/tear/{parent}` | 核证：回父号、齐集哈希、事件数、valid、父退灯、覆盖比 |
| `GET /orphan/events?parent=` | orph_relink 事件流 |

自动化（纯标准库，可 `python3 -I` 直跑）：

- `backend/tests/assert_reparent_atomic.py`：12 条原子性用例；
- `backend/tests/orphan_lock.py`：父退窗口改挂抢锁对抗（退出码 0=如期顶回/放行）。

夹具：`fixtures/06-orphan-reparent-tear/` 下 `closure_hash_exit/`、`child_relink_evt/`、`orphan_none/`。
