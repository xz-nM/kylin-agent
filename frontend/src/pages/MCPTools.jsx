import { useState, useEffect } from "react";

const API_BASE = "http://127.0.0.1:8000";

const CATEGORY_NAMES = {
  monitor: "系统监控",
  management: "服务管理",
  log: "日志分析",
  file: "文件管理",
  security: "安全检查",
  custom: "自定义",
};

const RISK_COLORS = {
  low: "#22c55e",
  medium: "#f59e0b",
  high: "#ef4444",
  critical: "#dc2626",
};

export function MCPTools() {
  const [categories, setCategories] = useState({});
  const [total, setTotal] = useState(0);
  const [expandedCat, setExpandedCat] = useState(null);
  const [testResult, setTestResult] = useState(null);
  const [testTool, setTestTool] = useState(null);

  useEffect(() => {
    fetchTools();
  }, []);

  async function fetchTools() {
    try {
      const res = await fetch(`${API_BASE}/mcp/tools`);
      const data = await res.json();
      setCategories(data.categories || {});
      setTotal(data.total || 0);
    } catch (err) {
      console.error(err);
    }
  }

  async function testToolCall(toolName) {
    setTestTool(toolName);
    setTestResult(null);
    try {
      const res = await fetch(`${API_BASE}/mcp/execute`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ tool_name: toolName, args: {}, confirmed: true }),
      });
      const data = await res.json();
      setTestResult(data);
    } catch (err) {
      setTestResult({ status: "error", message: err.message });
    }
  }

  return (
    <div>
      <h1 style={styles.pageTitle}>MCP 工具管理</h1>

      <p style={styles.subtitle}>
        已注册 <strong style={{ color: "#38bdf8" }}>{total}</strong> 个 MCP 工具
      </p>

      {/* 工具分类展示 */}
      <div style={styles.toolGrid}>
        {Object.entries(categories).map(([cat, tools]) => (
          <div key={cat} style={styles.categoryCard}>
            <div
              style={styles.categoryHeader}
              onClick={() => setExpandedCat(expandedCat === cat ? null : cat)}
            >
              <h3 style={styles.categoryTitle}>
                {CATEGORY_NAMES[cat] || cat}
              </h3>
              <span style={styles.toolCount}>{tools.length} 个工具</span>
              <span style={styles.expandIcon}>
                {expandedCat === cat ? "▼" : "▶"}
              </span>
            </div>

            {(expandedCat === cat || expandedCat === null) && (
              <div style={styles.toolList}>
                {tools.map((tool, i) => (
                  <div key={i} style={styles.toolItem}>
                    <div style={styles.toolInfo}>
                      <span style={styles.toolName}>{tool.name}</span>
                      <span style={{ ...styles.riskDot, backgroundColor: RISK_COLORS[tool.risk_level] || "#64748b" }}></span>
                      <span style={styles.toolRisk}>{tool.risk_level}</span>
                    </div>
                    <p style={styles.toolDesc}>{tool.description}</p>
                    <button
                      onClick={() => testToolCall(tool.name)}
                      style={styles.testBtn}
                    >
                      测试
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        ))}
      </div>

      {/* 测试结果 */}
      {testResult && (
        <div style={styles.resultBox}>
          <h3 style={styles.resultTitle}>
            测试结果: {testTool}
            <span style={{ color: testResult.status === "success" ? "#22c55e" : "#ef4444", marginLeft: "12px" }}>
              [{testResult.status}]
            </span>
          </h3>
          <pre style={styles.resultContent}>
            {JSON.stringify(testResult, null, 2)}
          </pre>
          <button onClick={() => setTestResult(null)} style={styles.closeBtn}>
            关闭
          </button>
        </div>
      )}
    </div>
  );
}

const styles = {
  pageTitle: { fontSize: "28px", fontWeight: "bold", marginBottom: "8px", color: "#f1f5f9" },
  subtitle: { fontSize: "15px", color: "#64748b", marginBottom: "24px" },
  toolGrid: { display: "flex", flexDirection: "column", gap: "16px" },
  categoryCard: { backgroundColor: "#1e293b", borderRadius: "16px", overflow: "hidden" },
  categoryHeader: { padding: "16px 20px", display: "flex", alignItems: "center", gap: "12px", cursor: "pointer", borderBottom: "1px solid #334155" },
  categoryTitle: { fontSize: "16px", fontWeight: "600", color: "#e2e8f0", margin: 0, flex: 1 },
  toolCount: { fontSize: "13px", color: "#64748b" },
  expandIcon: { fontSize: "12px", color: "#64748b" },
  toolList: { padding: "8px 16px 16px" },
  toolItem: { display: "flex", alignItems: "center", gap: "16px", padding: "12px 16px", backgroundColor: "#0f172a", borderRadius: "10px", marginTop: "8px" },
  toolInfo: { display: "flex", alignItems: "center", gap: "8px", minWidth: "200px" },
  toolName: { fontSize: "14px", fontWeight: "600", color: "#38bdf8", fontFamily: "monospace" },
  riskDot: { width: "8px", height: "8px", borderRadius: "50%", display: "inline-block" },
  toolRisk: { fontSize: "12px", color: "#64748b" },
  toolDesc: { flex: 1, fontSize: "13px", color: "#94a3b8" },
  testBtn: { padding: "6px 16px", backgroundColor: "#1e40af", color: "white", border: "none", borderRadius: "8px", cursor: "pointer", fontSize: "13px", flexShrink: 0 },
  resultBox: { marginTop: "20px", backgroundColor: "#1e293b", borderRadius: "16px", padding: "20px" },
  resultTitle: { fontSize: "16px", color: "#e2e8f0", marginBottom: "12px" },
  resultContent: { backgroundColor: "#0f172a", padding: "16px", borderRadius: "10px", fontSize: "13px", color: "#22c55e", overflow: "auto", maxHeight: "400px", lineHeight: "1.6" },
  closeBtn: { marginTop: "12px", padding: "8px 20px", backgroundColor: "#334155", color: "#e2e8f0", border: "none", borderRadius: "8px", cursor: "pointer" },
};
