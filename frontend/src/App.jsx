import React from "react";
import { NavLink, Route, Routes } from "react-router-dom";
import 入口 from "./pages/入口.jsx";
import 进程树 from "./pages/进程树.jsx";
import 信号廊 from "./pages/信号廊.jsx";
import 退出账 from "./pages/退出账.jsx";
import 收尸闸 from "./pages/收尸闸.jsx";
import 收尸验 from "./pages/收尸验.jsx";
import 过继页 from "./pages/过继页.jsx";

const 链 = [
  ["/", "入口"],
  ["/进程树", "进程树"],
  ["/信号廊", "信号廊"],
  ["/退出账", "退出账"],
  ["/收尸闸", "收尸闸"],
  ["/收尸验", "收尸验"],
  ["/过继页", "过继页"],
];

export default function App() {
  return (
    <div className="壳">
      <main className="主">
        <Routes>
          <Route path="/" element={<入口 />} />
          <Route path="/进程树" element={<进程树 />} />
          <Route path="/信号廊" element={<信号廊 />} />
          <Route path="/退出账" element={<退出账 />} />
          <Route path="/收尸闸" element={<收尸闸 />} />
          <Route path="/收尸验" element={<收尸验 />} />
          <Route path="/过继页" element={<过继页 />} />
        </Routes>
      </main>
      <footer className="底坞">
        <div className="坞牌">
          <div>
            <div className="坞英">Reapbay · Process</div>
            <h1 className="坞名">收<span>尸</span>湾</h1>
          </div>
          <p className="坞骨">进程入树后投递信号、退出落账进收割队列；僵尸须被收割，孤儿过继到哨兵，收尸验核对队列与进程态同票。</p>
        </div>
        <nav className="坞导">
          {链.map(([to, l]) => (
            <NavLink key={to} to={to} end={to === "/"} className={({ isActive }) => (isActive ? "亮" : "")}>
              {l}
            </NavLink>
          ))}
          <span className="坞脚">SYS · KERNEL · :7300</span>
        </nav>
      </footer>
    </div>
  );
}
