import React from "react";

export default function Table({ columns, rows, empty = "暂无行" }) {
  const list = Array.isArray(rows) ? rows : [];
  return (
    <div className="表壳">
      <table className="表">
        <thead>
          <tr>
            {columns.map((c) => (
              <th key={c.key}>{c.title}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {list.length === 0 ? (
            <tr>
              <td colSpan={columns.length} className="空行">
                {empty}
              </td>
            </tr>
          ) : (
            list.map((r, i) => (
              <tr key={r.编号 ?? r.令号 ?? r.账号 ?? r.收号 ?? r.进程号 ?? i}>
                {columns.map((c) => (
                  <td key={c.key} className={c.className?.(r) || ""}>
                    {c.render ? c.render(r) : String(r[c.key] ?? "—")}
                  </td>
                ))}
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
}
