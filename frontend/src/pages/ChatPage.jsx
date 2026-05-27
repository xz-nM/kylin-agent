import { useState, useRef, useEffect } from "react";

const API_BASE = "http://127.0.0.1:8000";

export function ChatPage() {
  // ========== 会话列表 ==========
  const [sessions, setSessions] = useState([]);
  const [activeSessionId, setActiveSessionId] = useState(null);
  const [sidebarOpen, setSidebarOpen] = useState(true);

  // ========== 当前对话 ==========
  const [messages, setMessages] = useState([
    { role: "assistant", content: "您好！我是麒麟安全智能运维 Agent，请描述您的问题。", time: "" },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [riskModal, setRiskModal] = useState(null);

  const messagesEndRef = useRef(null);
  const chatContainerRef = useRef(null);

  // ========== 初始化 ==========
  useEffect(() => {
    fetchSessions();
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  // ========== 会话管理 ==========
  async function fetchSessions() {
    try {
      const res = await fetch(`${API_BASE}/sessions`);
      const data = await res.json();
      setSessions(data.sessions || []);
    } catch (err) {
      console.error(err);
    }
  }

  async function createSession() {
    try {
      const res = await fetch(`${API_BASE}/sessions`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title: "新对话" }),
      });
      const data = await res.json();
      setActiveSessionId(data.session_id);
      setMessages([
        { role: "assistant", content: "您好！我是麒麟安全智能运维 Agent，请描述您的问题。", time: "" },
      ]);
      fetchSessions();
    } catch (err) {
      console.error(err);
    }
  }

  async function loadSession(sessionId) {
    try {
      const res = await fetch(`${API_BASE}/sessions/${sessionId}`);
      const data = await res.json();
      setActiveSessionId(sessionId);
      const msgs = data.messages || [];
      if (msgs.length === 0) {
        setMessages([
          { role: "assistant", content: "您好！我是麒麟安全智能运维 Agent，请描述您的问题。", time: "" },
        ]);
      } else {
        setMessages(msgs);
      }
    } catch (err) {
      console.error(err);
    }
  }

  async function deleteSession(sessionId) {
    try {
      await fetch(`${API_BASE}/sessions/${sessionId}`, { method: "DELETE" });
      if (activeSessionId === sessionId) {
        setActiveSessionId(null);
        setMessages([
          { role: "assistant", content: "您好！我是麒麟安全智能运维 Agent，请描述您的问题。", time: "" },
        ]);
      }
      fetchSessions();
    } catch (err) {
      console.error(err);
    }
  }

  // ========== 对话交互 ==========
  async function handleSend() {
    if (!input.trim()) return;
    const userMsg = input.trim();
    const now = new Date().toLocaleTimeString();
    setInput("");

    const userMessage = { role: "user", content: userMsg, time: now };
    const updatedMessages = [...messages, userMessage];
    setMessages(updatedMessages);
    setLoading(true);

    // 自动创建会话
    let sessionId = activeSessionId;
    if (!sessionId) {
      try {
        const res = await fetch(`${API_BASE}/sessions`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ title: userMsg.slice(0, 30) }),
        });
        const data = await res.json();
        sessionId = data.session_id;
        setActiveSessionId(sessionId);
        fetchSessions();
      } catch (err) {
        console.error(err);
      }
    }

    // 保存用户消息
    if (sessionId) {
      try {
        await fetch(`${API_BASE}/sessions/${sessionId}/messages`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ role: "user", content: userMsg }),
        });
      } catch (err) {
        console.error(err);
      }
    }

    try {
      const res = await fetch(`${API_BASE}/ai/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: userMsg, cpu: 0, memory: 0, disk: 0 }),
      });
      const data = await res.json();

      if (data.status === "need_confirmation") {
        setRiskModal({
          message: data.analysis,
          tool: data.tool,
          args: data.args,
          risk_level: data.risk_level,
        });
        const warningMsg = `⚠️ ${data.analysis}\n\n风险等级: **${data.risk_level}**\n需要您确认后才能继续执行。`;
        setMessages((prev) => [...prev, { role: "assistant", content: warningMsg, time: new Date().toLocaleTimeString() }]);
        if (sessionId) saveAssistantMsg(sessionId, warningMsg);
      } else if (data.status === "blocked") {
        const blockedMsg = `🚫 ${data.analysis}`;
        setMessages((prev) => [...prev, { role: "assistant", content: blockedMsg, time: new Date().toLocaleTimeString() }]);
        if (sessionId) saveAssistantMsg(sessionId, blockedMsg);
      } else {
        let response = data.analysis || "分析完成";
        if (data.repair_suggestions?.length > 0) {
          response += "\n\n---\n\n**🛠 修复建议:**\n";
          data.repair_suggestions.forEach((r, i) => {
            response += `\n${i + 1}. **${r.issue}**\n   ${r.suggestion}\n   \`${r.command}\``;
          });
        }
        if (data.risk_level) {
          response = `[风险等级: ${data.risk_level.toUpperCase()}]\n\n` + response;
        }
        setMessages((prev) => [...prev, { role: "assistant", content: response, time: new Date().toLocaleTimeString() }]);
        if (sessionId) saveAssistantMsg(sessionId, response);
      }
    } catch (err) {
      const errMsg = "❌ 请求失败，请检查后端服务是否正常运行。";
      setMessages((prev) => [...prev, { role: "assistant", content: errMsg, time: new Date().toLocaleTimeString() }]);
      if (sessionId) saveAssistantMsg(sessionId, errMsg);
    }
    setLoading(false);
  }

  async function saveAssistantMsg(sessionId, content) {
    try {
      await fetch(`${API_BASE}/sessions/${sessionId}/messages`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ role: "assistant", content }),
      });
    } catch (err) {
      console.error(err);
    }
  }

  async function confirmHighRisk() {
    if (!riskModal) return;
    try {
      const res = await fetch(`${API_BASE}/mcp/execute`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          tool_name: riskModal.tool,
          args: riskModal.args,
          confirmed: true,
        }),
      });
      const data = await res.json();
      const resultMsg = `✅ 高危操作已确认执行\n\`\`\`json\n${JSON.stringify(data, null, 2)}\n\`\`\``;
      setMessages((prev) => [...prev, { role: "assistant", content: resultMsg, time: new Date().toLocaleTimeString() }]);
      if (activeSessionId) saveAssistantMsg(activeSessionId, resultMsg);
    } catch (err) {
      setMessages((prev) => [...prev, { role: "assistant", content: "❌ 执行失败", time: new Date().toLocaleTimeString() }]);
    }
    setRiskModal(null);
  }

  function handleKeyDown(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  }

  // ========== 渲染 ==========
  return (
    <div style={styles.pageContainer}>
      {/* 左侧历史边栏 */}
      <div style={{ ...styles.sidebar, width: sidebarOpen ? "280px" : "0px", minWidth: sidebarOpen ? "280px" : "0px" }}>
        <div style={styles.sidebarHeader}>
          <h3 style={styles.sidebarTitle}>对话历史</h3>
          <button onClick={createSession} style={styles.newChatBtn} title="新建对话">
            ＋
          </button>
        </div>

        <div style={styles.sessionList}>
          {sessions.length === 0 && (
            <p style={styles.emptyHint}>暂无对话记录，<br />输入问题开始新的对话</p>
          )}
          {sessions.map((s) => (
            <div
              key={s.session_id}
              style={{
                ...styles.sessionItem,
                backgroundColor: activeSessionId === s.session_id ? "#1e3a5f" : "transparent",
              }}
              onClick={() => loadSession(s.session_id)}
            >
              <div style={styles.sessionInfo}>
                <span style={styles.sessionTitle}>{s.title || "新对话"}</span>
                <span style={styles.sessionMeta}>
                  {s.message_count} 条消息 · {s.updated_at?.slice(0, 10) || ""}
                </span>
              </div>
              <button
                style={styles.deleteBtn}
                onClick={(e) => {
                  e.stopPropagation();
                  deleteSession(s.session_id);
                }}
                title="删除"
              >
                ✕
              </button>
            </div>
          ))}
        </div>
      </div>

      {/* 中间主聊天区域 */}
      <div style={styles.mainChat}>
        {/* 顶栏 */}
        <div style={styles.chatHeader}>
          <button
            style={styles.toggleSidebarBtn}
            onClick={() => setSidebarOpen(!sidebarOpen)}
          >
            {sidebarOpen ? "◀" : "▶"}
          </button>
          <h2 style={styles.chatTitle}>智能运维对话</h2>
          {activeSessionId && (
            <span style={styles.sessionBadge}>会话 #{activeSessionId}</span>
          )}
        </div>

        {/* 消息列表 */}
        <div style={styles.chatBox} ref={chatContainerRef}>
          {messages.map((msg, i) => (
            <div
              key={i}
              style={{
                ...styles.messageRow,
                flexDirection: msg.role === "user" ? "row-reverse" : "row",
              }}
            >
              <div
                style={{
                  ...styles.avatar,
                  backgroundColor: msg.role === "user" ? "#3b82f6" : "#1e40af",
                }}
              >
                {msg.role === "user" ? "U" : "AI"}
              </div>
              <div
                style={{
                  ...styles.bubble,
                  backgroundColor: msg.role === "user" ? "#1e3a5f" : "#1e293b",
                  borderBottomRightRadius: msg.role === "user" ? "4px" : "16px",
                  borderBottomLeftRadius: msg.role === "user" ? "16px" : "4px",
                }}
              >
                <pre style={styles.messageContent}>{msg.content}</pre>
                {msg.time && <span style={styles.msgTime}>{msg.time}</span>}
              </div>
            </div>
          ))}
          {loading && (
            <div style={styles.typingIndicator}>
              <div style={styles.typingDot}></div>
              <div style={styles.typingDot}></div>
              <div style={styles.typingDot}></div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* 输入框 */}
        <div style={styles.inputArea}>
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="请输入运维问题，如：查看CPU使用率、为什么nginx无法启动、清理/tmp下7天前的文件…"
            style={styles.input}
            rows={2}
            disabled={loading}
          />
          <button onClick={handleSend} disabled={loading || !input.trim()} style={styles.sendBtn}>
            {loading ? "⏳" : "发送"}
          </button>
        </div>
      </div>

      {/* 风险确认弹窗 */}
      {riskModal && (
        <div style={styles.modalOverlay}>
          <div style={styles.modal}>
            <h3 style={{ ...styles.modalTitle, color: "#ef4444" }}>⚠️ 高危操作确认</h3>
            <p style={styles.modalText}>{riskModal.message}</p>
            <div style={styles.modalInfo}>
              <span>风险等级: <b style={{ color: "#ef4444" }}>{riskModal.risk_level?.toUpperCase()}</b></span>
              <span>工具: <code style={styles.modalCode}>{riskModal.tool}</code></span>
            </div>
            <p style={styles.modalWarning}>
              ⚡ 请注意：高危操作可能影响系统稳定，请确保您了解该操作的后果。
            </p>
            <div style={styles.modalActions}>
              <button onClick={() => setRiskModal(null)} style={styles.cancelBtn}>
                取消
              </button>
              <button onClick={confirmHighRisk} style={styles.confirmBtn}>
                ⚠ 确认执行
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

const styles = {
  // ===== 整体布局 =====
  pageContainer: { display: "flex", height: "calc(100vh - 48px)", gap: 0 },
  sidebar: {
    backgroundColor: "#1a2332",
    borderRight: "1px solid #334155",
    display: "flex",
    flexDirection: "column",
    overflow: "hidden",
    transition: "all 0.3s ease",
  },
  sidebarHeader: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    padding: "16px",
    borderBottom: "1px solid #334155",
  },
  sidebarTitle: { fontSize: "15px", fontWeight: "600", color: "#94a3b8", margin: 0 },
  newChatBtn: {
    width: "32px", height: "32px", borderRadius: "8px", border: "1px solid #3b82f6",
    backgroundColor: "transparent", color: "#3b82f6", cursor: "pointer",
    fontSize: "18px", display: "flex", alignItems: "center", justifyContent: "center",
  },
  sessionList: { flex: 1, overflow: "auto", padding: "8px" },
  emptyHint: { color: "#475569", fontSize: "13px", textAlign: "center", padding: "24px 16px" },
  sessionItem: {
    display: "flex", alignItems: "center", padding: "12px", borderRadius: "10px",
    cursor: "pointer", marginBottom: "4px", transition: "all 0.15s",
  },
  sessionInfo: { flex: 1, minWidth: 0 },
  sessionTitle: { display: "block", fontSize: "14px", color: "#e2e8f0", fontWeight: "500",
    overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" },
  sessionMeta: { display: "block", fontSize: "11px", color: "#64748b", marginTop: "4px" },
  deleteBtn: {
    width: "24px", height: "24px", borderRadius: "6px", border: "none",
    backgroundColor: "transparent", color: "#64748b", cursor: "pointer",
    fontSize: "12px", flexShrink: 0,
  },

  // ===== 聊天主体 =====
  mainChat: { flex: 1, display: "flex", flexDirection: "column", overflow: "hidden" },
  chatHeader: {
    display: "flex", alignItems: "center", gap: "12px", padding: "12px 20px",
    borderBottom: "1px solid #1e293b", flexShrink: 0,
  },
  toggleSidebarBtn: {
    width: "28px", height: "28px", borderRadius: "6px", border: "1px solid #334155",
    backgroundColor: "transparent", color: "#94a3b8", cursor: "pointer", fontSize: "12px",
  },
  chatTitle: { fontSize: "18px", fontWeight: "600", color: "#f1f5f9", margin: 0, flex: 1 },
  sessionBadge: {
    fontSize: "11px", color: "#38bdf8", backgroundColor: "rgba(56,189,248,0.1)",
    padding: "4px 10px", borderRadius: "6px", fontFamily: "monospace",
  },

  // ===== 消息区域 =====
  chatBox: {
    flex: 1, overflow: "auto", padding: "20px", backgroundColor: "#0f172a",
    display: "flex", flexDirection: "column", gap: "16px",
  },
  messageRow: { display: "flex", gap: "12px", alignItems: "flex-start", maxWidth: "100%" },
  avatar: {
    width: "36px", height: "36px", borderRadius: "50%", display: "flex",
    alignItems: "center", justifyContent: "center", color: "white",
    fontSize: "14px", fontWeight: "bold", flexShrink: 0,
  },
  bubble: {
    maxWidth: "75%", padding: "12px 18px", borderRadius: "16px",
  },
  messageContent: {
    margin: 0, whiteSpace: "pre-wrap", wordBreak: "break-word",
    fontFamily: "inherit", fontSize: "14px", lineHeight: "1.7", color: "#e2e8f0",
  },
  msgTime: {
    display: "block", fontSize: "10px", color: "#64748b", marginTop: "8px", textAlign: "right",
  },
  typingIndicator: {
    display: "flex", gap: "6px", padding: "12px", alignItems: "center",
  },
  typingDot: {
    width: "8px", height: "8px", borderRadius: "50%", backgroundColor: "#3b82f6",
    animation: "pulse 1s infinite",
  },

  // ===== 输入区 =====
  inputArea: {
    display: "flex", gap: "12px", padding: "16px 20px", borderTop: "1px solid #1e293b",
    backgroundColor: "#0f172a", flexShrink: 0,
  },
  input: {
    flex: 1, padding: "12px 16px", borderRadius: "12px", border: "1px solid #334155",
    backgroundColor: "#1e293b", color: "#e2e8f0", fontSize: "14px",
    resize: "none", fontFamily: "inherit",
  },
  sendBtn: {
    padding: "12px 24px", backgroundColor: "#3b82f6", color: "white",
    border: "none", borderRadius: "12px", cursor: "pointer",
    fontSize: "16px", fontWeight: "600", alignSelf: "flex-end",
    minWidth: "70px",
  },

  // ===== 风险弹窗 =====
  modalOverlay: {
    position: "fixed", top: 0, left: 0, right: 0, bottom: 0,
    backgroundColor: "rgba(0,0,0,0.65)", display: "flex", alignItems: "center",
    justifyContent: "center", zIndex: 1000,
  },
  modal: {
    backgroundColor: "#1e293b", borderRadius: "20px", padding: "32px",
    maxWidth: "520px", width: "90%", boxShadow: "0 20px 60px rgba(0,0,0,0.5)",
  },
  modalTitle: { fontSize: "20px", marginBottom: "16px" },
  modalText: { color: "#cbd5e1", lineHeight: "1.7", marginBottom: "16px" },
  modalInfo: { display: "flex", gap: "20px", marginBottom: "16px", color: "#94a3b8", fontSize: "13px" },
  modalCode: {
    fontFamily: "monospace", color: "#38bdf8",
    backgroundColor: "rgba(56,189,248,0.1)", padding: "2px 8px", borderRadius: "4px",
  },
  modalWarning: { color: "#f59e0b", fontSize: "13px", marginBottom: "24px", lineHeight: "1.5" },
  modalActions: { display: "flex", gap: "12px", justifyContent: "flex-end" },
  cancelBtn: {
    padding: "10px 24px", backgroundColor: "#334155", color: "#e2e8f0",
    border: "none", borderRadius: "10px", cursor: "pointer", fontSize: "14px",
  },
  confirmBtn: {
    padding: "10px 24px", backgroundColor: "#dc2626", color: "white",
    border: "none", borderRadius: "10px", cursor: "pointer", fontWeight: "600", fontSize: "14px",
  },
};
