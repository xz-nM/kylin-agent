import { useState, useRef, useEffect } from "react";

export function ChatPage() {
  const [messages, setMessages] = useState([
    { role: "assistant", content: "您好！我是麒麟安全智能运维 Agent，请描述您的问题。" },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [riskModal, setRiskModal] = useState(null);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function handleSend() {
    if (!input.trim()) return;
    const userMsg = input.trim();
    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: userMsg }]);
    setLoading(true);

    try {
      const res = await fetch("http://127.0.0.1:8000/ai/chat", {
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
        setMessages((prev) => [
          ...prev,
          { role: "assistant", content: `⚠️ ${data.analysis}\n\n风险等级: **${data.risk_level}**\n需要您确认后才能继续执行。` },
        ]);
      } else if (data.status === "blocked") {
        setMessages((prev) => [...prev, { role: "assistant", content: `🚫 ${data.analysis}` }]);
      } else {
        let response = data.analysis || "分析完成";
        if (data.repair_suggestions?.length > 0) {
          response += "\n\n---\n\n**🛠 修复建议:**\n";
          data.repair_suggestions.forEach((r, i) => {
            response += `\n${i + 1}. **${r.issue}**\n   ${r.suggestion}\n   \`${r.command}\`\n`;
          });
        }
        setMessages((prev) => [...prev, { role: "assistant", content: response }]);
      }
    } catch (err) {
      setMessages((prev) => [...prev, { role: "assistant", content: "❌ 请求失败，请检查后端服务是否正常运行。" }]);
    }
    setLoading(false);
  }

  async function confirmHighRisk() {
    if (!riskModal) return;
    try {
      const res = await fetch("http://127.0.0.1:8000/mcp/execute", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          tool_name: riskModal.tool,
          args: riskModal.args,
          confirmed: true,
        }),
      });
      const data = await res.json();
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: `✅ 高危操作已确认执行\n\`\`\`json\n${JSON.stringify(data, null, 2)}\n\`\`\`` },
      ]);
    } catch (err) {
      setMessages((prev) => [...prev, { role: "assistant", content: "❌ 执行失败" }]);
    }
    setRiskModal(null);
  }

  function handleKeyDown(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  }

  return (
    <div style={styles.container}>
      <h1 style={styles.pageTitle}>智能运维对话</h1>

      {/* 对话历史 */}
      <div style={styles.chatBox}>
        {messages.map((msg, i) => (
          <div
            key={i}
            style={{
              ...styles.message,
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
            </div>
          </div>
        ))}
        <div ref={messagesEndRef} />
      </div>

      {/* 输入区 */}
      <div style={styles.inputArea}>
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="请输入运维问题，例如：系统是否异常？"
          style={styles.input}
          rows={2}
        />
        <button onClick={handleSend} disabled={loading} style={styles.sendBtn}>
          {loading ? "分析中..." : "发送"}
        </button>
      </div>

      {/* 风险确认弹窗 */}
      {riskModal && (
        <div style={styles.modalOverlay}>
          <div style={styles.modal}>
            <h3 style={{ ...styles.modalTitle, color: "#ef4444" }}>⚠️ 高危操作确认</h3>
            <p style={styles.modalText}>{riskModal.message}</p>
            <p style={styles.modalRisk}>
              风险等级: <span style={{ color: "#ef4444", fontWeight: "bold" }}>{riskModal.risk_level}</span>
            </p>
            <div style={styles.modalActions}>
              <button onClick={() => setRiskModal(null)} style={styles.cancelBtn}>
                取消
              </button>
              <button onClick={confirmHighRisk} style={styles.confirmBtn}>
                确认执行
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

const styles = {
  container: { display: "flex", flexDirection: "column", height: "calc(100vh - 48px)" },
  pageTitle: { fontSize: "28px", fontWeight: "bold", marginBottom: "16px", color: "#f1f5f9", flexShrink: 0 },
  chatBox: { flex: 1, overflow: "auto", padding: "16px", backgroundColor: "#0f172a", borderRadius: "16px", marginBottom: "16px", display: "flex", flexDirection: "column", gap: "16px" },
  message: { display: "flex", gap: "12px", alignItems: "flex-start" },
  avatar: { width: "36px", height: "36px", borderRadius: "50%", display: "flex", alignItems: "center", justifyContent: "center", color: "white", fontSize: "14px", fontWeight: "bold", flexShrink: 0 },
  bubble: { maxWidth: "80%", padding: "14px 18px", borderRadius: "16px" },
  messageContent: { margin: 0, whiteSpace: "pre-wrap", fontFamily: "inherit", fontSize: "14px", lineHeight: "1.7", color: "#e2e8f0" },
  inputArea: { display: "flex", gap: "12px", flexShrink: 0 },
  input: { flex: 1, padding: "14px 18px", borderRadius: "12px", border: "1px solid #334155", backgroundColor: "#1e293b", color: "#e2e8f0", fontSize: "14px", resize: "none", fontFamily: "inherit" },
  sendBtn: { padding: "14px 28px", backgroundColor: "#3b82f6", color: "white", border: "none", borderRadius: "12px", cursor: "pointer", fontSize: "15px", fontWeight: "600", alignSelf: "flex-end" },
  modalOverlay: { position: "fixed", top: 0, left: 0, right: 0, bottom: 0, backgroundColor: "rgba(0,0,0,0.6)", display: "flex", alignItems: "center", justifyContent: "center", zIndex: 1000 },
  modal: { backgroundColor: "#1e293b", borderRadius: "20px", padding: "32px", maxWidth: "480px", width: "90%" },
  modalTitle: { fontSize: "20px", marginBottom: "16px" },
  modalText: { color: "#cbd5e1", lineHeight: "1.6", marginBottom: "12px" },
  modalRisk: { color: "#94a3b8", fontSize: "14px", marginBottom: "24px" },
  modalActions: { display: "flex", gap: "12px", justifyContent: "flex-end" },
  cancelBtn: { padding: "10px 24px", backgroundColor: "#334155", color: "#e2e8f0", border: "none", borderRadius: "10px", cursor: "pointer" },
  confirmBtn: { padding: "10px 24px", backgroundColor: "#ef4444", color: "white", border: "none", borderRadius: "10px", cursor: "pointer", fontWeight: "600" },
};
