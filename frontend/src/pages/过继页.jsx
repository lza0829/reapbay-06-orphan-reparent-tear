import React, { useEffect, useState } from "react";
import { 取, 递 } from "../api.js";
import Table from "../Table.jsx";

const 手法 = [
  ["抹哈希", "抹掉退出账闭包哈希"],
  ["抹事件", "清空 orph- 重挂事件"],
  ["裸翻灯", "删尽证据只留父态灯"],
  ["砍半", "把一半孩子拨回旧父"],
];

export default function 过继页() {
  const [parent, setParent] = useState("pP");
  const [v, setV] = useState(null);
  const [树, set树] = useState([]);
  const [账, set账] = useState([]);
  const [err, setErr] = useState("");

  const 核 = () =>
    取("/orphan/tear/" + encodeURIComponent(parent))
      .then(setV)
      .catch((e) => setErr(String(e.message || e)));
  const 刷树 = () =>
    取("/进程树")
      .then(set树)
      .catch((e) => setErr(String(e.message || e)));
  const 刷账 = () =>
    取("/退出账")
      .then(set账)
      .catch((e) => setErr(String(e.message || e)));

  useEffect(() => {
    刷树();
    刷账();
  }, []);

  const 跑 = (path, body) =>
    递(path, body)
      .then(() => {
        setErr("");
        刷树();
        刷账();
        核();
      })
      .catch((e) => setErr(String(e.message || e)));

  const 灯色 = (r) => (r.父退灯 ? "通" : "拒");

  const 总览行 = v
    ? [
        { 项: "父退灯（唯一布尔灯）", 值: String(v.父退灯), 臂态: v.父退灯 ? "齐" : "缺" },
        { 项: "valid", 值: String(v.valid), 臂态: v.valid ? "齐" : "缺" },
        { 项: "错误码", 值: v.错误码 || "—", 臂态: v.错误码 ? "缺" : "齐" },
        { 项: "父态", 值: v.父态 || "—", 臂态: "齐" },
        { 项: "原子数（快照分母）", 值: v.原子数, 臂态: "齐" },
        { 项: "已改挂数", 值: v.已改挂数, 臂态: "齐" },
        { 项: "覆盖比", 值: Number(v.覆盖比).toFixed(3), 臂态: v.覆盖比 === 1 ? "齐" : "缺" },
      ]
    : [];

  // 双臂只出文本臂态（无着色 class），不渲染成可独立为真的布尔灯
  const 双臂 = v
    ? [
        { 臂: "退出账闭包哈希臂", 臂态: v.哈希臂, 凭据: v.闭包哈希短码 || "缺" },
        { 臂: "子边重挂事件表臂", 臂态: v.事件臂, 凭据: `事件 ${v.事件数}/${v.原子数}` },
      ]
    : [];

  return (
    <div>
      <h1 className="题">过继页 · 孤儿过继撕裂</h1>
      <p className="述">
        父退出闸：退出账闭包哈希写入与全部子父字段改挂同票同成败，每个子留 orph- 重挂事件。
        唯一布尔灯是「父退灯」；哈希臂/事件臂只给文本臂态，不画成两套同时为真的灯。
      </p>
      {err && <pre className="码">{err}</pre>}

      <div className="行">
        <input value={parent} onChange={(e) => setParent(e.target.value)} placeholder="父进程号" />
        <button className="主钮" onClick={核}>
          核证 /orphan/tear
        </button>
        <button className="次" onClick={() => 跑("/orphan/exit", { 进程号: parent, 退出码: 0 })}>
          父退出（同票改挂）
        </button>
        {手法.map(([m, t]) => (
          <button key={m} className="次" title={t} onClick={() => 跑("/orphan/tear", { 父进程号: parent, 手法: m })}>
            {m}
          </button>
        ))}
      </div>

      <h2 className="节题">核证摘要（回父号 / 齐集哈希 / 事件数 / valid）</h2>
      <Table
        columns={[
          { key: "项", title: "项" },
          {
            key: "值",
            title: "值",
            className: (r) => (r.项.startsWith("父退灯") ? (r.值 === "true" ? "通" : "拒") : ""),
          },
        ]}
        rows={总览行}
        empty="输入父进程号后点核证"
      />

      <h2 className="节题">双臂互斥（仅文本臂态，非独立灯）</h2>
      <Table
        columns={[
          { key: "臂", title: "臂" },
          { key: "臂态", title: "臂态（文本）" },
          { key: "凭据", title: "凭据（哈希短码 / 事件数）" },
        ]}
        rows={双臂}
        empty="—"
      />

      <h2 className="节题">子明细 · 父退灯 / 子父字段 / 覆盖比</h2>
      <Table
        columns={[
          {
            key: "父退灯",
            title: "父退灯",
            render: (r) => (v.父退灯 ? "绿" : "灭"),
            className: () => 灯色({ 父退灯: v?.父退灯 }),
          },
          { key: "child_pid", title: "child_pid" },
          { key: "old_ppid", title: "old_ppid" },
          { key: "new_ppid", title: "new_ppid", render: (r) => r.new_ppid || "—" },
          { key: "seq", title: "seq", render: (r) => r.seq ?? "—" },
          { key: "当前父字段", title: "子父字段（当前）" },
          {
            key: "已改挂",
            title: "已改挂",
            render: (r) => (r.已改挂 ? "是" : "否（撕裂点）"),
            className: (r) => (r.已改挂 ? "通" : "拒"),
          },
          { key: "有事件", title: "有 orph- 事件", render: (r) => (r.有事件 ? "是" : "缺") },
        ]}
        rows={v?.子明细 || []}
        empty="无子（orphan_none 口径：直接过，覆盖比 1.0）"
      />

      <h2 className="节题">
        orph_relink 重挂事件流（事件号 orph- 前缀，按 seq / 子号排序）
      </h2>
      <Table
        columns={[
          { key: "事件号", title: "事件号" },
          { key: "child_pid", title: "child_pid" },
          { key: "old_ppid", title: "old_ppid" },
          { key: "new_ppid", title: "new_ppid" },
          { key: "seq", title: "seq" },
        ]}
        rows={v?.事件流 || []}
        empty="无事件"
      />

      <h2 className="节题">进程树（父字段视图）</h2>
      <Table
        columns={[
          { key: "进程号", title: "进程号" },
          { key: "父进程号", title: "父进程号", render: (r) => r.父进程号 || "—" },
          { key: "态", title: "态", className: (r) => (r.态 === "僵尸" ? "僵" : r.态 === "已收" ? "收" : "跑") },
        ]}
        rows={树}
      />

      <h2 className="节题">退出账（含 orphan_closure_hash 短码）</h2>
      <Table
        columns={[
          { key: "账号", title: "账号" },
          { key: "进程号", title: "进程号" },
          { key: "退出码", title: "退出码" },
          {
            key: "orphan_closure_hash",
            title: "orphan_closure_hash",
            render: (r) => (r.orphan_closure_hash ? r.orphan_closure_hash.slice(0, 12) : "缺（臂灭）"),
            className: (r) => (r.orphan_closure_hash ? "通" : "拒"),
          },
        ]}
        rows={账}
      />
    </div>
  );
}
