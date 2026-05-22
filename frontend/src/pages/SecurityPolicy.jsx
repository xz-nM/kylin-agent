import { useState, useEffect } from "react";

const API_BASE = "http://127.0.0.1:8000";

export function SecurityPolicy() {
  const [rules, setRules] = useState([]);
  const [policies, setPolicies] = useState([]);
  const [settings, setSettings] = useState(null);
  const [activeTab, setActiveTab] = useState("rules");
  const [newRule, setNewRule] = useState({ keyword: "", risk_level: "medium", description: "" });

  useEffect(() => {
    fetchRules();
    fetchPolicies();
    fetchSettings();
  }, []);

  async function fetchRules() {
    try {
      const res = await fetch(`${API_BASE}/risk/rules`);
      const data = await res.json();
      setRules(data.rules || []);
    } catch (err) {
      console.error(err);
    }
  }

  async function fetchPolicies() {
    try {
      const res = await fetch(`${API_BASE}/security/policies`);
      const data = await res.json();
      setPolicies(data.policies || []);
    } catch (err) {
      console.error(err);
    }
  }

  async function fetchSettings() {
    try {
      const res = await fetch(`${API_BASE}/security/settings`);
      const data = await res.json();
      setSettings(data);
    } catch (err) {
      console.error(err);
    }
  }

  async function addRule() {
    if (!newRule.keyword.trim()) return;
    try {
      await fetch(`${API_BASE}/risk/rules`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(newRule),
      });
      setNewRule({ keyword: "", risk_level: "medium", description: "" });
      fetchRules();
    } catch (err) {
      console.error(err);
    }
  }

  async function toggleRule(id, enabled) {
    try {
      await fetch(`${API_BASE}/risk/rules/${id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ enabled: !enabled }),
      });
      fetchRules();
    } catch (err) {
      console.error(err);
    }
  }

  async function deleteRule(id) {
    try {
      await fetch(`${API_BASE}/risk/rules/${id}`, { method: "DELETE" });
      fetchRules();
    } catch (err) {
      console.error(err);
    }
  }

  const RISK_COLORS = {
    low: "#22c55e", medium: "#f59e0b", high: "#ef4444", critical: "#dc2626",
  };

  return (
    <div>
      <h1 style={styles.pageTitle}>安全策略管理</h1>

      {/* 安全概览卡片 */}
      {settings && (
        <div style={styles.statsRow}>
          <div style={styles.statCard}>
            <span style={styles.statValue}>{settings.active_risk_rules}</span>
            <span style={styles.statLabel}>活跃风险规则</span>
          </div>
          <div style={styles.statCard}>
            <span style={styles.statValue}>{settings.active_policies}</span>
            <span style={styles.statLabel}>活跃安全策略</span>
          </div>
          <div style={styles.statCard}>
            <span style={{ ...styles.statValue, color: "#f59e0b" }}>{settings.require_confirmation ? "开启" : "关闭"}</span>
            <span style={styles.statLabel}>人工确认</span>
          </div>
          <div style={styles.statCard}>
            <span style={{ ...styles.statValue, color: "#ef4444" }}>{settings.default_action}</span>
            <span style={styles.statLabel}>默认动作</span>
          </div>
        </div>
      )}

      {/* 标签切换 */}
      <div style={styles.tabs}>
        <button
          style={{ ...styles.tab, backgroundColor: activeTab === "rules" ? "#1e40af" : "#1e293b" }}
          onClick={() => setActiveTab("rules")}
        >
          风险规则
        </button>
        <button
          style={{ ...styles.tab, backgroundColor: activeTab === "policies" ? "#1e40af" : "#1e293b" }}
          onClick={() => setActiveTab("policies")}
        >
          安全策略
        </button>
      </div>

      {/* 风险规则列表 */}
      {activeTab === "rules" && (
        <div>
          <div style={styles.addForm}>
            <input
              placeholder="关键词"
              value={newRule.keyword}
              onChange={(e) => setNewRule({ ...newRule, keyword: e.target.value })}
              style={styles.input}
            />
            <select
              value={newRule.risk_level}
              onChange={(e) => setNewRule({ ...newRule, risk_level: e.target.value })}
              style={styles.select}
            >
              <option value="low">低风险</option>
              <option value="medium">中风险</option>
              <option value="high">高风险</option>
              <option value="critical">严重风险</option>
            </select>
            <input
              placeholder="描述"
              value={newRule.description}
              onChange={(e) => setNewRule({ ...newRule, description: e.target.value })}
              style={styles.input}
            />
            <button onClick={addRule} style={styles.addBtn}>
              添加规则
            </button>
          </div>

          <div style={styles.listContainer}>
            <table style={styles.table}>
              <thead>
                <tr>
                  <th style={styles.th}>关键词</th>
                  <th style={styles.th}>风险等级</th>
                  <th style={styles.th}>描述</th>
                  <th style={styles.th}>状态</th>
                  <th style={styles.th}>操作</th>
                </tr>
              </thead>
              <tbody>
                {rules.map((rule) => (
                  <tr key={rule.id} style={styles.tr}>
                    <td style={{ ...styles.td, fontFamily: "monospace", color: "#22c55e" }}>{rule.keyword}</td>
                    <td style={styles.td}>
                      <span style={{ ...styles.badge, backgroundColor: RISK_COLORS[rule.risk_level] || "#64748b" }}>
                        {rule.risk_level}
                      </span>
                    </td>
                    <td style={styles.td}>{rule.description || "-"}</td>
                    <td style={styles.td}>
                      <span style={{ color: rule.enabled ? "#22c55e" : "#64748b" }}>
                        {rule.enabled ? "启用" : "禁用"}
                      </span>
                    </td>
                    <td style={styles.td}>
                      <button onClick={() => toggleRule(rule.id, rule.enabled)} style={styles.actionBtn}>
                        {rule.enabled ? "禁用" : "启用"}
                      </button>
                      <button onClick={() => deleteRule(rule.id)} style={{ ...styles.actionBtn, color: "#ef4444" }}>
                        删除
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* 安全策略列表 */}
      {activeTab === "policies" && (
        <div style={styles.listContainer}>
          <table style={styles.table}>
            <thead>
              <tr>
                <th style={styles.th}>策略名称</th>
                <th style={styles.th}>类型</th>
                <th style={styles.th}>匹配模式</th>
                <th style={styles.th}>动作</th>
                <th style={styles.th}>状态</th>
                <th style={styles.th}>描述</th>
              </tr>
            </thead>
            <tbody>
              {policies.map((p) => (
                <tr key={p.id} style={styles.tr}>
                  <td style={styles.td}>{p.policy_name}</td>
                  <td style={styles.td}>{p.policy_type}</td>
                  <td style={{ ...styles.td, fontFamily: "monospace", color: "#38bdf8" }}>{p.pattern}</td>
                  <td style={styles.td}>{p.action}</td>
                  <td style={styles.td}>
                    <span style={{ color: p.enabled ? "#22c55e" : "#64748b" }}>
                      {p.enabled ? "启用" : "禁用"}
                    </span>
                  </td>
                  <td style={styles.td}>{p.description || "-"}</td>
                </tr>
              ))}
              {policies.length === 0 && (
                <tr>
                  <td colSpan={6} style={{ ...styles.td, textAlign: "center", color: "#64748b", padding: "40px" }}>
                    暂无安全策略
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

const styles = {
  pageTitle: { fontSize: "28px", fontWeight: "bold", marginBottom: "24px", color: "#f1f5f9" },
  statsRow: { display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: "16px", marginBottom: "24px" },
  statCard: { backgroundColor: "#1e293b", borderRadius: "12px", padding: "20px", textAlign: "center" },
  statValue: { display: "block", fontSize: "28px", fontWeight: "bold", color: "#38bdf8" },
  statLabel: { display: "block", fontSize: "13px", color: "#64748b", marginTop: "4px" },
  tabs: { display: "flex", gap: "8px", marginBottom: "20px" },
  tab: { padding: "10px 24px", border: "none", borderRadius: "10px", color: "#e2e8f0", cursor: "pointer", fontSize: "15px" },
  addForm: { display: "flex", gap: "12px", marginBottom: "20px", flexWrap: "wrap" },
  input: { padding: "10px 16px", borderRadius: "10px", border: "1px solid #334155", backgroundColor: "#1e293b", color: "#e2e8f0", fontSize: "14px", flex: 1, minWidth: "150px" },
  select: { padding: "10px 16px", borderRadius: "10px", border: "1px solid #334155", backgroundColor: "#1e293b", color: "#e2e8f0", fontSize: "14px" },
  addBtn: { padding: "10px 24px", backgroundColor: "#22c55e", color: "white", border: "none", borderRadius: "10px", cursor: "pointer", fontWeight: "600" },
  listContainer: { backgroundColor: "#1e293b", borderRadius: "16px", overflow: "hidden" },
  table: { width: "100%", borderCollapse: "collapse" },
  th: { padding: "14px 16px", textAlign: "left", fontSize: "13px", color: "#64748b", borderBottom: "1px solid #334155", fontWeight: "600" },
  tr: { borderBottom: "1px solid #1a2332" },
  td: { padding: "12px 16px", fontSize: "14px", color: "#cbd5e1" },
  badge: { padding: "4px 10px", borderRadius: "6px", color: "white", fontSize: "12px", fontWeight: "500" },
  actionBtn: { padding: "4px 12px", backgroundColor: "transparent", color: "#38bdf8", border: "1px solid #38bdf8", borderRadius: "6px", cursor: "pointer", marginRight: "8px", fontSize: "12px" },
};
