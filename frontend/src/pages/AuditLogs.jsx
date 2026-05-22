import { useState, useEffect } from "react";

const API_BASE = "http://127.0.0.1:8000";

const RISK_COLORS = {
  low: "#22c55e",
  medium: "#f59e0b",
  high: "#ef4444",
  critical: "#dc2626",
};

export function AuditLogs() {
  const [logs, setLogs] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(false);
  const [filters, setFilters] = useState({ risk_level: "", user: "", start_time: "", end_time: "" });
  const [stats, setStats] = useState(null);

  useEffect(() => {
    fetchLogs();
    fetchStats();
  }, [page]);

  async function fetchLogs() {
    setLoading(true);
    try {
      const params = new URLSearchParams({ page, page_size: 15 });
      if (filters.risk_level) params.append("risk_level", filters.risk_level);
      if (filters.user) params.append("user", filters.user);
      if (filters.start_time) params.append("start_time", filters.start_time);
      if (filters.end_time) params.append("end_time", filters.end_time);

      const res = await fetch(`${API_BASE}/audit/logs?${params}`);
      const data = await res.json();
      setLogs(data.logs || []);
      setTotal(data.total || 0);
    } catch (err) {
      console.error(err);
    }
    setLoading(false);
  }

  async function fetchStats() {
    try {
      const res = await fetch(`${API_BASE}/audit/statistics`);
      const data = await res.json();
      setStats(data);
    } catch (err) {
      console.error(err);
    }
  }

  function handleSearch() {
    setPage(1);
    fetchLogs();
  }

  const totalPages = Math.max(1, Math.ceil(total / 15));

  return (
    <div>
      <h1 style={styles.pageTitle}>审计日志</h1>

      {/* 统计概览 */}
      {stats && (
        <div style={styles.statsRow}>
          <div style={styles.statCard}>
            <span style={styles.statValue}>{stats.total_operations || 0}</span>
            <span style={styles.statLabel}>总操作数</span>
          </div>
          <div style={styles.statCard}>
            <span style={{ ...styles.statValue, color: "#ef4444" }}>{stats.risk_distribution?.critical || 0}</span>
            <span style={styles.statLabel}>严重风险</span>
          </div>
          <div style={styles.statCard}>
            <span style={{ ...styles.statValue, color: "#f59e0b" }}>{stats.risk_distribution?.high || 0}</span>
            <span style={styles.statLabel}>高风险</span>
          </div>
          <div style={styles.statCard}>
            <span style={{ ...styles.statValue, color: "#22c55e" }}>{stats.risk_distribution?.low || 0}</span>
            <span style={styles.statLabel}>低风险</span>
          </div>
        </div>
      )}

      {/* 筛选栏 */}
      <div style={styles.filterBar}>
        <select
          value={filters.risk_level}
          onChange={(e) => setFilters({ ...filters, risk_level: e.target.value })}
          style={styles.select}
        >
          <option value="">全部风险等级</option>
          <option value="low">低风险</option>
          <option value="medium">中风险</option>
          <option value="high">高风险</option>
          <option value="critical">严重风险</option>
        </select>
        <input
          type="text"
          placeholder="操作员"
          value={filters.user}
          onChange={(e) => setFilters({ ...filters, user: e.target.value })}
          style={styles.input}
        />
        <input
          type="text"
          placeholder="开始时间 (2026-05-15 14:00:00)"
          value={filters.start_time}
          onChange={(e) => setFilters({ ...filters, start_time: e.target.value })}
          style={styles.input}
        />
        <input
          type="text"
          placeholder="结束时间"
          value={filters.end_time}
          onChange={(e) => setFilters({ ...filters, end_time: e.target.value })}
          style={styles.input}
        />
        <button onClick={handleSearch} style={styles.searchBtn}>
          查询
        </button>
      </div>

      {/* 日志列表 */}
      <div style={styles.tableContainer}>
        <table style={styles.table}>
          <thead>
            <tr>
              <th style={styles.th}>时间</th>
              <th style={styles.th}>用户</th>
              <th style={styles.th}>输入</th>
              <th style={styles.th}>命令</th>
              <th style={styles.th}>风险等级</th>
              <th style={styles.th}>状态</th>
            </tr>
          </thead>
          <tbody>
            {logs.map((log) => (
              <tr key={log.id} style={styles.tr}>
                <td style={styles.td}>{log.time}</td>
                <td style={styles.td}>{log.user}</td>
                <td style={{ ...styles.td, maxWidth: "200px", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{log.input}</td>
                <td style={{ ...styles.td, maxWidth: "200px", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", color: "#22c55e" }}>{log.command || "-"}</td>
                <td style={styles.td}>
                  <span style={{ ...styles.riskBadge, backgroundColor: RISK_COLORS[log.risk_level] || "#64748b" }}>
                    {log.risk_level}
                  </span>
                </td>
                <td style={styles.td}>
                  <span style={{ color: log.status === "success" || log.status === "completed" ? "#22c55e" : "#ef4444" }}>
                    {log.status}
                  </span>
                </td>
              </tr>
            ))}
            {logs.length === 0 && (
              <tr>
                <td colSpan={6} style={{ ...styles.td, textAlign: "center", color: "#64748b", padding: "40px" }}>
                  {loading ? "加载中..." : "暂无审计日志"}
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {/* 分页 */}
      <div style={styles.pagination}>
        <button disabled={page <= 1} onClick={() => setPage(page - 1)} style={styles.pageBtn}>
          上一页
        </button>
        <span style={styles.pageInfo}>
          第 {page} / {totalPages} 页（共 {total} 条）
        </span>
        <button disabled={page >= totalPages} onClick={() => setPage(page + 1)} style={styles.pageBtn}>
          下一页
        </button>
      </div>
    </div>
  );
}

const styles = {
  pageTitle: { fontSize: "28px", fontWeight: "bold", marginBottom: "24px", color: "#f1f5f9" },
  statsRow: { display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: "16px", marginBottom: "24px" },
  statCard: { backgroundColor: "#1e293b", borderRadius: "12px", padding: "20px", textAlign: "center" },
  statValue: { display: "block", fontSize: "32px", fontWeight: "bold", color: "#38bdf8" },
  statLabel: { display: "block", fontSize: "13px", color: "#64748b", marginTop: "4px" },
  filterBar: { display: "flex", gap: "12px", marginBottom: "20px", flexWrap: "wrap" },
  select: { padding: "10px 16px", borderRadius: "10px", border: "1px solid #334155", backgroundColor: "#1e293b", color: "#e2e8f0", fontSize: "14px" },
  input: { padding: "10px 16px", borderRadius: "10px", border: "1px solid #334155", backgroundColor: "#1e293b", color: "#e2e8f0", fontSize: "14px", minWidth: "160px", flex: 1 },
  searchBtn: { padding: "10px 24px", backgroundColor: "#3b82f6", color: "white", border: "none", borderRadius: "10px", cursor: "pointer", fontWeight: "600" },
  tableContainer: { backgroundColor: "#1e293b", borderRadius: "16px", overflow: "hidden" },
  table: { width: "100%", borderCollapse: "collapse" },
  th: { padding: "14px 16px", textAlign: "left", fontSize: "13px", color: "#64748b", borderBottom: "1px solid #334155", fontWeight: "600" },
  tr: { borderBottom: "1px solid #1a2332" },
  td: { padding: "12px 16px", fontSize: "14px", color: "#cbd5e1" },
  riskBadge: { padding: "4px 10px", borderRadius: "6px", color: "white", fontSize: "12px", fontWeight: "500" },
  pagination: { display: "flex", justifyContent: "center", alignItems: "center", gap: "16px", marginTop: "20px" },
  pageBtn: { padding: "8px 20px", backgroundColor: "#1e293b", color: "#e2e8f0", border: "1px solid #334155", borderRadius: "8px", cursor: "pointer", disabled: { opacity: 0.5, cursor: "not-allowed" } },
  pageInfo: { color: "#94a3b8", fontSize: "14px" },
};
