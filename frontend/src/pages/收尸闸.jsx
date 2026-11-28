import React, { useEffect, useState } from "react";
import { 取, 递 } from "../api.js";
import Table from "../Table.jsx";

export default function 收尸闸() {
  const [q, setQ] = useState([]);
  const [rp, setRp] = useState([]);
  const [err, setErr] = useState("");
  const reload = async () => {
    setQ(await 取("/收割队列"));
    setRp(await 取("/收尸账"));
  };
  useEffect(() => {
    reload().catch((e) => setErr(String(e.message || e)));
  }, []);
  const 收 = async (pid) => {
    await 递("/收尸账/收割", { 僵尸进程号: pid });
    reload();
  };
  return (
    <div>
      <h1 className="题">收尸闸</h1>
      <p className="述">待收队列与收尸账。无队列行时拒收割（失败闭）。</p>
      {err && <pre className="码">{err}</pre>}
      <div className="行">
        <button className="次" onClick={() => reload()}>
          刷新
        </button>
      </div>
      <h2 className="节题">收割队列</h2>
      <Table
        columns={[
          { key: "编号", title: "编号" },
          { key: "僵尸进程号", title: "僵尸进程号" },
          { key: "入队时", title: "入队时" },
          { key: "状态", title: "状态" },
          {
            key: "操作",
            title: "操作",
            render: (r) =>
              r.状态 === "待收" ? (
                <button className="主钮" onClick={() => 收(r.僵尸进程号)}>
                  收割
                </button>
              ) : (
                "—"
              ),
          },
        ]}
        rows={q}
      />
      <h2 className="节题">收尸账</h2>
      <Table
        columns={[
          { key: "收号", title: "收号" },
          { key: "僵尸进程号", title: "僵尸进程号" },
          { key: "收割方", title: "收割方" },
          { key: "收割时", title: "收割时" },
          { key: "说明", title: "说明", render: (r) => r.说明 || "—" },
        ]}
        rows={rp}
      />
    </div>
  );
}
