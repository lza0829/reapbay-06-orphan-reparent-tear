from datetime import datetime, timezone

from app.db import 连接
from app.modules import 孤儿过继撕裂, 进程信号收尸

STUBS = [
    "信号掩码继承",
    "组信号广播",
    "停止态续投",
    "等待半截收割",
    "僵尸挂账",
    "孤儿过继撕裂",
    "会话领袖信号",
    "管道关闭投递",
    "闹钟定时投递",
    "核心转储闸",
    "优先级抢投",
    "双亲争收",
    "进程组杀令",
    "忽略信号审计",
    "双分叉落账",
    "僵尸容量闸",
    "过继到哨兵",
    "信号队列溢出",
]

建表 = """
CREATE TABLE IF NOT EXISTS 进程树 (
  进程号 TEXT PRIMARY KEY,
  父进程号 TEXT NOT NULL DEFAULT '',
  名 TEXT NOT NULL,
  态 TEXT NOT NULL DEFAULT '运行',
  信号掩码 TEXT NOT NULL DEFAULT '',
  入树时 TEXT NOT NULL,
  更新时 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS 信号廊 (
  令号 TEXT PRIMARY KEY,
  目标进程号 TEXT NOT NULL,
  信号名 TEXT NOT NULL,
  状态 TEXT NOT NULL DEFAULT '在途',
  投递时 TEXT NOT NULL,
  说明 TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS 退出账 (
  账号 TEXT PRIMARY KEY,
  进程号 TEXT NOT NULL,
  退出码 INTEGER NOT NULL,
  退出时 TEXT NOT NULL,
  说明 TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS 收尸账 (
  收号 TEXT PRIMARY KEY,
  僵尸进程号 TEXT NOT NULL,
  收割方 TEXT NOT NULL,
  收割时 TEXT NOT NULL,
  说明 TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS 空桩 (
  名 TEXT PRIMARY KEY,
  状态 TEXT NOT NULL DEFAULT '空桩'
);
"""


def 现在() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def 初始化库() -> None:
    c = 连接()
    c.executescript(建表)
    进程信号收尸.初始化(c)
    孤儿过继撕裂.初始化(c)
    for 名 in STUBS:
        c.execute("INSERT OR IGNORE INTO 空桩(名,状态) VALUES(?, '空桩')", (名,))
    c.execute(
        "UPDATE 空桩 SET 状态='启用' WHERE 名=?", (孤儿过继撕裂.名,)
    )
    c.commit()
    c.close()
