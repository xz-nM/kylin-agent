import { useState } from "react";
import { Dashboard } from "./pages/Dashboard";
import { ChatPage } from "./pages/ChatPage";
import { AuditLogs } from "./pages/AuditLogs";
import { SecurityPolicy } from "./pages/SecurityPolicy";
import { MCPTools } from "./pages/MCPTools";

const NAV_ITEMS = [
  { key: "dashboard", label: "系统监控", icon: "📊" },
  { key: "chat", label: "智能对话", icon: "💬" },
  { key: "audit", label: "审计日志", icon: "📋" },
  { key: "security", label: "安全策略", icon: "🔒" },
  { key: "mcp", label: "MCP 工具", icon: "🔧" },
];

function App() {
  const [activeTab, setActiveTab] = useState("dashboard");

  return (
    <div style={styles.container}>
      {/* 侧边导航 */}
      <nav style={styles.sidebar}>
        <div style={styles.logo}>
          <h2 style={styles.logoText}>麒麟 Agent</h2>
          <span style={styles.version}>V1.0</span>
        </div>

        <div style={styles.navItems}>
          {NAV_ITEMS.map((item) => (
            <button
              key={item.key}
              style={{
                ...styles.navBtn,
                backgroundColor:
                  activeTab === item.key ? "#1e40af" : "transparent",
              }}
              onClick={() => setActiveTab(item.key)}
            >
              <span style={styles.navIcon}>{item.icon}</span>
              <span>{item.label}</span>
            </button>
          ))}
        </div>

        <div style={styles.sidebarFooter}>
          <span style={styles.footerText}>LoongArch + 麒麟 V11</span>
        </div>
      </nav>

      {/* 主内容区 */}
      <main style={styles.main}>
        {activeTab === "dashboard" && <Dashboard />}
        {activeTab === "chat" && <ChatPage />}
        {activeTab === "audit" && <AuditLogs />}
        {activeTab === "security" && <SecurityPolicy />}
        {activeTab === "mcp" && <MCPTools />}
      </main>
    </div>
  );
}

const styles = {
  container: {
    display: "flex",
    height: "100vh",
    backgroundColor: "#0f172a",
    color: "#e2e8f0",
    fontFamily: "'Segoe UI', 'PingFang SC', 'Microsoft YaHei', sans-serif",
  },
  sidebar: {
    width: "220px",
    backgroundColor: "#1e293b",
    display: "flex",
    flexDirection: "column",
    borderRight: "1px solid #334155",
    flexShrink: 0,
  },
  logo: {
    padding: "24px 20px",
    borderBottom: "1px solid #334155",
    display: "flex",
    alignItems: "baseline",
    gap: "8px",
  },
  logoText: {
    fontSize: "20px",
    fontWeight: "bold",
    color: "#38bdf8",
    margin: 0,
  },
  version: {
    fontSize: "12px",
    color: "#64748b",
  },
  navItems: {
    flex: 1,
    padding: "12px",
    display: "flex",
    flexDirection: "column",
    gap: "4px",
  },
  navBtn: {
    display: "flex",
    alignItems: "center",
    gap: "12px",
    padding: "12px 16px",
    borderRadius: "10px",
    border: "none",
    color: "#e2e8f0",
    cursor: "pointer",
    fontSize: "15px",
    textAlign: "left",
    transition: "all 0.2s",
    width: "100%",
  },
  navIcon: {
    fontSize: "18px",
    width: "24px",
    textAlign: "center",
  },
  sidebarFooter: {
    padding: "16px 20px",
    borderTop: "1px solid #334155",
    textAlign: "center",
  },
  footerText: {
    fontSize: "11px",
    color: "#475569",
  },
  main: {
    flex: 1,
    overflow: "auto",
    padding: "24px",
  },
};

export default App;
