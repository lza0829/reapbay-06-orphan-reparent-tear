import React, { useEffect, useState } from "react";
import { 取, 递 } from "../api.js";

export default function 入口() {
  const [ov, setOv] = useState(null);
  const [err, setErr] = useState("");
  const reload = () => 取("/总览").then(setOv).catch((e) => setErr(String(e.message || e)));
  useEffect(() => { reload(); }, []);
  return (
    <div>
      <h1 className="题">入口</h1>
      <p className="述">先复位演示，再跑「父子退出」看子过继与僵尸入队，最后收割并对收尸验。</p>
      {err && <pre className="码">{err}</pre>}
      <div className="行">
        <button className="次" onClick={() => 递("/演示/复位").then(reload)}>演示复位</button>
        <button className="主钮" onClick={() => 递("/演示/父子退出").then(reload)}>演示父子退出</button>
        <button className="次" onClick={() => 递("/演示/收割").then(reload)}>演示收割</button>
        <button className="次" onClick={reload}>刷新总览</button>
      </div>
      {ov && (
        <div className="格">
          {Object.entries(ov).map(([k, v]) => (
            <div className="格项" key={k}><b>{String(v)}</b><span>{k}</span></div>
          ))}
        </div>
      )}
    </div>
  );
}
