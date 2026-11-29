"""孤儿过继撕裂 —— 空桩 06。

正确性死口径：父退出生效时，其原子集必须全部改挂完成，或留下可核的未齐事件；
「父退绿灯」与「子仍指向已退父且无事件」并存即 ORPHAN_SPLIT。

硬约束（钉在父退出闸）：
1. 父退出提交与全部改挂写同票同成败（BEGIN IMMEDIATE 单事务）；
2. 父退窗口外的改挂抢锁失败闭（窗口锁/僵尸旧父一律 ORPHAN_SPLIT 顶回）；
3. 半截改挂回滚后，孩子仍指向旧父、父态灯不翻；
4. 只翻父态灯非法：无退出账/哈希/事件证据的僵尸态校验必错。

过继落账双臂互斥但同票，缺一即灯不亮，禁止当成两套同时为真的灯：
- 退出账闭包哈希写入臂：父退出计算原子号闭包哈希，写入退出账并同票改挂全部子父字段，
  哈希校验失败则整票撤回；
- 子边重挂事件表臂：每个子追加重挂事件 orph-（child_pid/old_ppid/new_ppid/seq），
  父退绿灯须事件表覆盖快照，缺事件不得绿。
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone

__all__ = [
    "启用",
    "名",
    "错误码",
    "过继异常",
    "初始化",
    "事务",
    "现在",
    "闭包哈希",
    "父退出",
    "抢占改挂",
    "撕裂校验",
    "插窗口锁",
    "拔窗口锁",
    "演示撕裂",
]

启用 = True
名 = "孤儿过继撕裂"
错误码 = "ORPHAN_SPLIT"
哨兵 = "1"
事件流名 = "orph_relink"


class 过继异常(Exception):
    """所有失败闭路径统一携带 ORPHAN_SPLIT 错误码。"""

    def __init__(self, 说明: str, 码: str = 错误码):
        super().__init__(f"{码}: {说明}")
        self.错误码 = 码
        self.说明 = 说明


def 现在() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@contextmanager
def 事务(c: sqlite3.Connection):
    """同票同成败：BEGIN IMMEDIATE 拿写锁，任何异常整票 ROLLBACK。"""
    try:
        c.execute("BEGIN IMMEDIATE")
    except sqlite3.OperationalError as e:
        raise 过继异常(f"父退闸写锁抢占失败闭（{e}）") from e
    try:
        yield
        c.execute("COMMIT")
    except BaseException:
        c.execute("ROLLBACK")
        raise


def 初始化(c: sqlite3.Connection) -> None:
    c.execute(
        "CREATE TABLE IF NOT EXISTS 过继窗口锁 ("
        "父进程号 TEXT PRIMARY KEY, "
        "窗口起 TEXT NOT NULL, "
        "票号 TEXT NOT NULL)"
    )
    c.execute(
        "CREATE TABLE IF NOT EXISTS 孤儿快照 ("
        "账号 TEXT PRIMARY KEY, "
        "父进程号 TEXT NOT NULL, "
        "原子号集 TEXT NOT NULL, "
        "闭包哈希 TEXT NOT NULL, "
        "快照时 TEXT NOT NULL)"
    )
    c.execute(
        "CREATE TABLE IF NOT EXISTS 孤儿重挂事件 ("
        "事件号 TEXT PRIMARY KEY, "
        "账号 TEXT NOT NULL, "
        "child_pid TEXT NOT NULL, "
        "old_ppid TEXT NOT NULL, "
        "new_ppid TEXT NOT NULL, "
        "seq INTEGER NOT NULL, "
        "投递时 TEXT NOT NULL)"
    )
    # 旧库补列：退出账存闭包哈希（父退出行写 orphan_closure_hash）
    cols = [r["name"] for r in c.execute("PRAGMA table_info(退出账)").fetchall()]
    if "orphan_closure_hash" not in cols:
        c.execute("ALTER TABLE 退出账 ADD COLUMN orphan_closure_hash TEXT NOT NULL DEFAULT ''")


def 闭包哈希(父进程号: str, 原子号集: list[str]) -> tuple[str, str]:
    """原子号闭包哈希：规范化 JSON 的 sha256；短码取前 12 位入核证。"""
    规 = json.dumps(
        {"parent": 父进程号, "children": sorted(原子号集)},
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    full = hashlib.sha256(规.encode("utf-8")).hexdigest()
    return full, full[:12]


def _新父可用(c: sqlite3.Connection, 新父: str) -> None:
    row = c.execute("SELECT 态 FROM 进程树 WHERE 进程号=?", (新父,)).fetchone()
    if row is None:
        raise 过继异常(f"新父 {新父} 不在树")
    if row["态"] in ("僵尸", "已收"):
        raise 过继异常(f"新父 {新父} 态={row['态']} 不可接子")


def 父退出(
    c: sqlite3.Connection,
    进程号: str,
    退出码: int = 0,
    新父: str = 哨兵,
    窗口内回调=None,
    故障注入: str | None = None,
) -> dict:
    """父退出闸：退出账 + 闭包哈希 + 全部改挂 + orph- 事件 + 父态灯，同票同成败。"""
    ts = 现在()
    if 进程号 == 哨兵:
        raise 过继异常("哨兵不可退出")
    with 事务(c):
        p = c.execute("SELECT * FROM 进程树 WHERE 进程号=?", (进程号,)).fetchone()
        if p is None:
            raise 过继异常(f"进程 {进程号} 不在树")
        if p["态"] == "已收":
            raise 过继异常("已收进程不可再退出")
        if p["态"] == "僵尸":
            raise 过继异常("已是僵尸，父退闸拒重复出票")
        _新父可用(c, 新父)

        # 窗口锁：同票内持有，挡住一切外部改挂抢锁
        锁 = c.execute(
            "SELECT 1 FROM 过继窗口锁 WHERE 父进程号=?", (进程号,)
        ).fetchone()
        if 锁 is not None:
            raise 过继异常(f"父 {进程号} 退窗已开，改挂抢锁失败闭")
        票号 = "TKT-" + uuid.uuid4().hex[:10]
        c.execute(
            "INSERT INTO 过继窗口锁(父进程号,窗口起,票号) VALUES(?,?,?)",
            (进程号, ts, 票号),
        )
        try:
            # 原子快照：退出瞬间仍挂该父且未收的孩子，按子号排序，事后 fork 不入集
            kids = c.execute(
                "SELECT 进程号 FROM 进程树 "
                "WHERE 父进程号=? AND 态 != '已收' ORDER BY 进程号",
                (进程号,),
            ).fetchall()
            原子 = [k["进程号"] for k in kids]

            full, short = 闭包哈希(进程号, 原子)
            账号 = "EX-" + uuid.uuid4().hex[:10]

            # 臂一：退出账闭包哈希写入
            c.execute(
                "INSERT INTO 退出账(账号,进程号,退出码,退出时,说明,orphan_closure_hash) "
                "VALUES(?,?,?,?,?,?)",
                (账号, 进程号, int(退出码), ts, "", full),
            )
            c.execute(
                "INSERT INTO 孤儿快照(账号,父进程号,原子号集,闭包哈希,快照时) "
                "VALUES(?,?,?,?,?)",
                (账号, 进程号, json.dumps(原子, ensure_ascii=False), full, ts),
            )
            c.execute(
                "INSERT INTO 收割队列(僵尸进程号,入队时,状态) VALUES(?,?,'待收')",
                (进程号, ts),
            )

            # 臂二：同票改挂全部子父字段，并按子号顺序追加 orph- 重挂事件
            for seq, kid in enumerate(原子, start=1):
                c.execute(
                    "UPDATE 进程树 SET 父进程号=?, 更新时=? "
                    "WHERE 进程号=? AND 父进程号=?",
                    (新父, ts, kid, 进程号),
                )
                c.execute(
                    "INSERT INTO 孤儿重挂事件"
                    "(事件号,账号,child_pid,old_ppid,new_ppid,seq,投递时) "
                    "VALUES(?,?,?,?,?,?,?)",
                    (
                        f"orph-{账号}-{seq:03d}",
                        账号,
                        kid,
                        进程号,
                        新父,
                        seq,
                        ts,
                    ),
                )
                if 故障注入 == "改挂半截" and seq >= 2:
                    raise 过继异常("故障注入：改挂半截，整票撤回")

            # 哈希自校验：对不上整票撤回（灯绝不亮）
            重算, _ = 闭包哈希(进程号, 原子)
            if 重算 != full:
                raise 过继异常("闭包哈希自校验失败，整票撤回")

            if 窗口内回调 is not None:
                窗口内回调(c)

            # 父态灯最后翻：证据与改挂不齐，这一行永远到不了
            c.execute(
                "UPDATE 进程树 SET 态='僵尸', 更新时=? WHERE 进程号=?",
                (ts, 进程号),
            )
        finally:
            c.execute(
                "DELETE FROM 过继窗口锁 WHERE 父进程号=? AND 票号=?",
                (进程号, 票号),
            )

    return {
        "ok": True,
        "账号": 账号,
        "进程号": 进程号,
        "态": "僵尸",
        "过继数": len(原子),
        "原子数": len(原子),
        "事件数": len(原子),
        "覆盖比": 1.0 if not 原子 else 1.0,
        "orphan_closure_hash": full,
        "闭包哈希短码": short,
    }


def 插窗口锁(c: sqlite3.Connection, 父进程号: str) -> str:
    """测试/抢锁脚本用：在独立连接上开一个父退窗口，返回票号；调用方须拔窗。"""
    ts = 现在()
    票号 = "TKT-" + uuid.uuid4().hex[:10]
    c.execute(
        "INSERT INTO 过继窗口锁(父进程号,窗口起,票号) VALUES(?,?,?)",
        (父进程号, ts, 票号),
    )
    return 票号


def 拔窗口锁(c: sqlite3.Connection, 父进程号: str) -> None:
    c.execute("DELETE FROM 过继窗口锁 WHERE 父进程号=?", (父进程号,))


def 抢占改挂(c: sqlite3.Connection, child_pid: str, 新父: str) -> dict:
    """父退窗口外的改挂抢锁口：窗口内/撕裂态一律失败闭（ORPHAN_SPLIT）。

    所有闸口检查与写入收进同一张 BEGIN IMMEDIATE 票：拿写锁后重读数，
    杜绝「检查在窗外、写入在窗内」的 TOCTOU 漏放。
    """
    with 事务(c):
        kid = c.execute(
            "SELECT * FROM 进程树 WHERE 进程号=?", (child_pid,)
        ).fetchone()
        if kid is None:
            raise 过继异常(f"孩子 {child_pid} 不在树")
        if kid["态"] in ("僵尸", "已收"):
            raise 过继异常(f"孩子 {child_pid} 态={kid['态']} 不走改挂口")
        old_ppid = kid["父进程号"]

        锁 = c.execute(
            "SELECT 1 FROM 过继窗口锁 WHERE 父进程号=?", (old_ppid,)
        ).fetchone()
        if 锁 is not None:
            raise 过继异常(f"父 {old_ppid} 在父退窗口内，孩子 {child_pid} 改挂抢锁顶回")

        oldp = c.execute(
            "SELECT 态 FROM 进程树 WHERE 进程号=?", (old_ppid,)
        ).fetchone()
        if oldp is not None and oldp["态"] in ("僵尸", "已收"):
            # 孩子仍指已退父 = 撕裂态，禁止外部悄悄改挂抹平
            raise 过继异常(
                f"父 {old_ppid} 已退出而孩子 {child_pid} 仍指旧父（撕裂态），外部改挂顶回"
            )
        _新父可用(c, 新父)
        ts = 现在()
        c.execute(
            "UPDATE 进程树 SET 父进程号=?, 更新时=? WHERE 进程号=?",
            (新父, ts, child_pid),
        )
    return {"ok": True, "child_pid": child_pid, "old_ppid": old_ppid, "new_ppid": 新父}


def _终判(out: dict, 说明: list[str]) -> None:
    """唯一布尔灯：哈希臂齐 + 事件臂齐 + 无撕裂点 + 覆盖比 1.0 才允许绿。"""
    灯 = (
        out["哈希臂"] == "齐"
        and out["事件臂"] == "齐"
        and not out["撕裂点"]
        and out["覆盖比"] == 1.0
    )
    out["父退灯"] = 灯
    if not 灯:
        out["valid"] = False
        out["错误码"] = 错误码
        if out["撕裂点"]:
            说明.append("父退证据未齐而子仍指已退父：ORPHAN_SPLIT")


def 撕裂校验(c: sqlite3.Connection, parent: str) -> dict:
    """核证：回父号、齐集哈希、事件数、valid；父退灯与子父字段分开可核。"""
    说明: list[str] = []
    out: dict = {
        "父进程号": parent,
        "事件流名": 事件流名,
        "父态": None,
        "父退灯": False,
        "valid": True,
        "错误码": None,
        "账号": None,
        "闭包哈希": "",
        "闭包哈希短码": "",
        "齐集哈希": "缺",
        "哈希臂": "缺",
        "事件臂": "缺",
        "原子数": 0,
        "事件数": 0,
        "已改挂数": 0,
        "覆盖比": 1.0,
        "子明细": [],
        "事件流": [],
        "撕裂点": [],
        "缺事件": [],
        "事后子": [],
        "说明": 说明,
    }

    p = c.execute("SELECT * FROM 进程树 WHERE 进程号=?", (parent,)).fetchone()
    if p is None:
        out["valid"] = False
        out["错误码"] = 错误码
        说明.append("父进程不在树")
        return out
    out["父态"] = p["态"]

    账 = c.execute(
        "SELECT * FROM 退出账 WHERE 进程号=? ORDER BY 退出时 DESC, 账号",
        (parent,),
    ).fetchone()
    if 账 is None:
        if p["态"] == "僵尸":
            out["valid"] = False
            out["错误码"] = 错误码
            说明.append("只翻父态灯：态=僵尸却无退出账/哈希/事件，非法")
        else:
            说明.append("父未退出，无过继账可核")
        return out

    账号 = 账["账号"]
    out["账号"] = 账号
    存哈希 = 账["orphan_closure_hash"] or ""
    out["闭包哈希"] = 存哈希
    out["闭包哈希短码"] = 存哈希[:12]

    快照 = c.execute(
        "SELECT * FROM 孤儿快照 WHERE 账号=?", (账号,)
    ).fetchone()
    if 快照 is None:
        out["valid"] = False
        out["错误码"] = 错误码
        说明.append("孤儿快照缺失，原子集不可核")
        _终判(out, 说明)
        return out

    原子 = json.loads(快照["原子号集"])
    out["原子数"] = len(原子)
    重算, _ = 闭包哈希(parent, 原子)
    if not 存哈希:
        out["哈希臂"] = "缺"
        说明.append("退出账 orphan_closure_hash 被抹，哈希臂缺")
    elif 存哈希 != 重算 or 存哈希 != (快照["闭包哈希"] or ""):
        out["哈希臂"] = "不符"
        说明.append("闭包哈希对不上，按整票撤回口径判错")
    else:
        out["哈希臂"] = "齐"
    out["齐集哈希"] = out["哈希臂"]

    evs = c.execute(
        "SELECT * FROM 孤儿重挂事件 WHERE 账号=? ORDER BY seq",
        (账号,),
    ).fetchall()
    out["事件数"] = len(evs)
    out["事件流"] = [dict(e) for e in evs]
    ev_map = {e["child_pid"]: dict(e) for e in evs}
    seq列 = [e["seq"] for e in evs]
    seq顺 = seq列 == list(range(1, len(evs) + 1))
    for kid in 原子:
        ev = ev_map.get(kid)
        if ev is None or not seq顺 or ev["old_ppid"] != parent:
            out["缺事件"].append(kid)
    out["事件臂"] = "齐" if not out["缺事件"] and len(evs) == len(原子) else "缺"
    if out["事件臂"] != "齐":
        说明.append("事件表未覆盖原子快照，缺 orph- 事件不得绿")

    已改 = 0
    for kid in 原子:
        row = c.execute(
            "SELECT * FROM 进程树 WHERE 进程号=?", (kid,)
        ).fetchone()
        cur = row["父进程号"] if row is not None else None
        ev = ev_map.get(kid)
        ok = cur is not None and cur != parent
        if ok:
            已改 += 1
        else:
            out["撕裂点"].append(kid)
        out["子明细"].append(
            {
                "child_pid": kid,
                "old_ppid": ev["old_ppid"] if ev else parent,
                "new_ppid": ev["new_ppid"] if ev else None,
                "seq": ev["seq"] if ev else None,
                "当前父字段": cur,
                "已改挂": ok,
                "有事件": ev is not None,
            }
        )
    out["已改挂数"] = 已改
    out["覆盖比"] = (已改 / len(原子)) if 原子 else 1.0

    # 事后再 fork 的孩子不计入分母/撕裂点，只单列
    if 原子:
        q = ",".join("?" * len(原子))
        late = c.execute(
            f"SELECT 进程号 FROM 进程树 WHERE 父进程号=? AND 进程号 NOT IN ({q})",
            [parent, *原子],
        ).fetchall()
    else:
        late = c.execute(
            "SELECT 进程号 FROM 进程树 WHERE 父进程号=?", (parent,)
        ).fetchall()
    out["事后子"] = [r["进程号"] for r in late]

    _终判(out, 说明)
    return out


def 演示撕裂(c: sqlite3.Connection, 父进程号: str, 手法: str) -> dict:
    """演示用撕裂手法：抹哈希 / 抹事件 / 裸翻灯 / 砍半。"""
    账 = c.execute(
        "SELECT * FROM 退出账 WHERE 进程号=? ORDER BY 退出时 DESC, 账号",
        (父进程号,),
    ).fetchone()
    if 账 is None:
        raise 过继异常(f"父 {父进程号} 无退出账，先建账再撕裂")
    账号 = 账["账号"]
    with 事务(c):
        if 手法 == "抹哈希":
            c.execute(
                "UPDATE 退出账 SET orphan_closure_hash='' WHERE 账号=?", (账号,)
            )
            c.execute(
                "UPDATE 孤儿快照 SET 闭包哈希='' WHERE 账号=?", (账号,)
            )
        elif 手法 == "抹事件":
            c.execute("DELETE FROM 孤儿重挂事件 WHERE 账号=?", (账号,))
        elif 手法 == "裸翻灯":
            # 删尽证据，只留父态灯
            c.execute("DELETE FROM 孤儿重挂事件 WHERE 账号=?", (账号,))
            c.execute("DELETE FROM 孤儿快照 WHERE 账号=?", (账号,))
            c.execute("DELETE FROM 收割队列 WHERE 僵尸进程号=?", (父进程号,))
            c.execute("DELETE FROM 退出账 WHERE 账号=?", (账号,))
        elif 手法 == "砍半":
            evs = c.execute(
                "SELECT child_pid, old_ppid FROM 孤儿重挂事件 "
                "WHERE 账号=? ORDER BY seq",
                (账号,),
            ).fetchall()
            if not evs:
                raise 过继异常("无事件可砍半")
            for ev in evs[: max(1, len(evs) // 2)]:
                c.execute(
                    "UPDATE 进程树 SET 父进程号=? WHERE 进程号=?",
                    (ev["old_ppid"], ev["child_pid"]),
                )
        else:
            raise 过继异常(f"未知撕裂手法 {手法}")
    return {"ok": True, "父进程号": 父进程号, "手法": 手法}
