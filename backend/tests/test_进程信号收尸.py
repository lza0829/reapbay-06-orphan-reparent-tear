import os
import tempfile
import unittest
from pathlib import Path

# 指向临时库
os.environ["数据目录"] = tempfile.mkdtemp(prefix="reapbay-test-")

from app import seed
from app.db import 连接
from app.modules import 进程信号收尸


class T(unittest.TestCase):
    def setUp(self):
        seed.初始化库()
        c = 连接()
        进程信号收尸.演示复位(c)
        c.close()

    def test_退出入队收割(self):
        c = 连接()
        进程信号收尸.登记进程(c, "10", "A", "1")
        进程信号收尸.标记退出(c, "10", 1)
        v = 进程信号收尸.校验收尸(c)
        self.assertTrue(v["valid"])
        self.assertEqual(v["僵尸数"], 1)
        进程信号收尸.收割僵尸(c, "10")
        v2 = 进程信号收尸.校验收尸(c)
        self.assertTrue(v2["valid"])
        self.assertEqual(v2["僵尸数"], 0)
        c.close()

    def test_父退子过继(self):
        c = 连接()
        进程信号收尸.登记进程(c, "20", "P", "1")
        进程信号收尸.登记进程(c, "21", "C", "20")
        进程信号收尸.标记退出(c, "20", 0)
        child = c.execute("SELECT 父进程号,态 FROM 进程树 WHERE 进程号='21'").fetchone()
        self.assertEqual(child["父进程号"], "1")
        self.assertEqual(child["态"], "运行")
        c.close()


if __name__ == "__main__":
    unittest.main()
