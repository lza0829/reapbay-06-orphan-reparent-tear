#!/usr/bin/env python3
"""orphan_lock.py —— 父退窗口改挂抢锁对抗脚本（空桩 06）。

跑法（纯标准库 + 本仓 app 模块）：
    python3 -I backend/tests/orphan_lock.py

口径：父退窗口里给孩子再挂别人，必须被 ORPHAN_SPLIT 顶回去；
窗口锁释放后同一条改挂才放行。脚本以退出码表态：
    0 = 抢锁如期失败闭、放行如期成功；1 = 闸口漏人（实现有洞）。
"""

import json
import os
import sys
import tempfile
from pathlib import Path

_BACKEND = Path(__file__).resolve().parent.parent
if str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))

os.environ.setdefault("数据目录", tempfile.mkdtemp(prefix="reapbay-orphan-lock-"))

from app import seed  # noqa: E402
from app.db import 连接  # noqa: E402
from app.modules import 孤儿过继撕裂 as 裂  # noqa: E402
from app.modules import 进程信号收尸  # noqa: E402

父 = "pP"
孩子 = "pX"
外人 = "pO"


def main() -> int:
    报告 = {"窗口内抢锁": None, "窗口后改挂": None, "错误码": 裂.错误码}
    seed.初始化库()
    c窗 = 连接()
    c抢 = 连接()
    try:
        进程信号收尸.演示复位(c窗)
        进程信号收尸.登记进程(c窗, 父, "裂父", "1")
        for k in ("pX", "pY", "pZ"):
            进程信号收尸.登记进程(c窗, k, "裂子-" + k, 父)
        进程信号收尸.登记进程(c窗, 外人, "外人", "1")

        # 连接 A：开父退窗口并持锁（独立连接，模拟父退闸进行中）
        票号 = 裂.插窗口锁(c窗, 父)
        c窗.commit()

        # 连接 B：窗口内给孩子再挂别人 —— 必须顶回
        try:
            裂.抢占改挂(c抢, 孩子, 外人)
            报告["窗口内抢锁"] = "漏放（错误：窗口内改挂未被顶回）"
            print(json.dumps(报告, ensure_ascii=False, indent=2))
            return 1
        except 裂.过继异常 as e:
            if e.错误码 != 裂.错误码:
                报告["窗口内抢锁"] = f"错误码不符: {e.错误码}"
                return 1
            报告["窗口内抢锁"] = f"如期顶回（{e.说明}）"

        仍指 = c抢.execute(
            "SELECT 父进程号 FROM 进程树 WHERE 进程号=?", (孩子,)
        ).fetchone()["父进程号"]
        报告["顶回后父字段"] = 仍指
        if 仍指 != 父:
            报告["窗口内抢锁"] = "漏写（错误：顶回后父字段被改动）"
            return 1

        # 连接 A：关窗
        裂.拔窗口锁(c窗, 父)
        c窗.commit()

        # 连接 B：窗口外同条改挂 —— 放行
        ok = 裂.抢占改挂(c抢, 孩子, 外人)
        报告["窗口后改挂"] = "如期放行" if ok["new_ppid"] == 外人 else "异常"
        全通 = 报告["窗口后改挂"] == "如期放行"
        print(json.dumps(报告, ensure_ascii=False, indent=2))
        return 0 if 全通 else 1
    finally:
        c抢.close()
        c窗.close()


if __name__ == "__main__":
    sys.exit(main())
