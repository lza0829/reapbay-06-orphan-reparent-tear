import React, { useEffect, useState } from "react";
import { 取, 递 } from "../api.js";
import Table from "../Table.jsx";

export default function 信号廊() {
  const [rows, setRows] = useState([]);
  const [pid, setPid] = useState("10");
  const [err, setErr] = useState("");
  const reload = () => 取("/信号廊").then(setRows).catch((e) => setErr(String(e.message || e)));
  useEffect(() => {
    reload();
  }, []);
  return (
    <div>
      <h1 className="题">信号廊</h1>
      <p className="述">向运行中进程投递信号；命中掩码则记「掩码忽略」，不改进程态。</p>
      {err && <pre className="码">{err}</pre>}
      <div className="行">
        <input value={pid} onChange={(e) => setPid(e.target.value)} placeholder="目标进程号" />
        <button
          className="主钮"
          onClick={() => 递("/信号廊/投递", { 目标进程号: pid, 信号名: "SIGTERM" }).then(reload)}
        >
          投递 SIGTERM
        </button>
        <button
          className="次"
          onClick={() => 递("/进程树/掩码", { 进程号: pid, 信号掩码: "SIGTERM" }).then(reload)}
        >
          设掩码 SIGTERM
        </button>
        <button className="次" onClick={reload}>
          刷新
        </button>
      </div>
      <Table
        columns={[
          { key: "令号", title: "令号" },
          { key: "目标进程号", title: "目标进程号" },
          { key: "信号名", title: "信号名" },
          { key: "状态", title: "状态" },
          { key: "投递时", title: "投递时" },
          { key: "说明", title: "说明", render: (r) => r.说明 || "—" },
        ]}
        rows={rows}
      />
    </div>
  );
}
