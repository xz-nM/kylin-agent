import { useEffect, useState } from "react";
import {
  LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid, ResponsiveContainer, AreaChart, Area,
} from "recharts";

export function Dashboard() {
  const [chartData, setChartData] = useState([]);
  const [systemData, setSystemData] = useState({ cpu: 0, memory: 0, disk: 0, swap: 0 });
  const [alertMessage, setAlertMessage] = useState("");

  useEffect(() => {
    const ws = new WebSocket("ws://127.0.0.1:8000/ws/monitor");
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      setSystemData(data);

      if (data.cpu > 90 || data.memory > 85 || data.disk > 95) {
        setAlertMessage("⚠️ 系统存在高风险异常");
      } else {
        setAlertMessage("");
      }

      const time = new Date().toLocaleTimeString();
      setChartData((prev) => {
        const updated = [...prev, { time, cpu: data.cpu, memory: data.memory, disk: data.disk }];
        return updated.length > 20 ? updated.slice(-20) : updated;
      });
    };
    return () => ws.close();
  }, []);

  const getRiskColor = (value, threshold) => (value > threshold ? "#ef4444" : value > threshold * 0.8 ? "#f59e0b" : "#22c55e");

  return (
    <div>
      <h1 style={styles.pageTitle}>系统监控面板</h1>

      {alertMessage && <div style={styles.alertBox}>{alertMessage}</div>}

      {/* 指标卡片 */}
      <div style={styles.cardContainer}>
        <MetricCard title="CPU 使用率" value={systemData.cpu} unit="%" color={getRiskColor(systemData.cpu, 90)} />
        <MetricCard title="内存使用率" value={systemData.memory} unit="%" color={getRiskColor(systemData.memory, 85)} />
        <MetricCard title="磁盘使用率" value={systemData.disk} unit="%" color={getRiskColor(systemData.disk, 90)} />
        <MetricCard title="Swap 使用率" value={systemData.swap || 0} unit="%" color={getRiskColor(systemData.swap || 0, 70)} />
      </div>

      {/* 趋势图 */}
      <div style={styles.chartBox}>
        <h2 style={styles.sectionTitle}>系统资源趋势</h2>
        <ResponsiveContainer width="100%" height={320}>
          <AreaChart data={chartData}>
            <defs>
              <linearGradient id="colorCpu" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#38bdf8" stopOpacity={0.3} /><stop offset="95%" stopColor="#38bdf8" stopOpacity={0} /></linearGradient>
              <linearGradient id="colorMem" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#22c55e" stopOpacity={0.3} /><stop offset="95%" stopColor="#22c55e" stopOpacity={0} /></linearGradient>
              <linearGradient id="colorDisk" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#f97316" stopOpacity={0.3} /><stop offset="95%" stopColor="#f97316" stopOpacity={0} /></linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
            <XAxis dataKey="time" stroke="#64748b" fontSize={12} />
            <YAxis domain={[0, 100]} stroke="#64748b" fontSize={12} />
            <Tooltip contentStyle={{ backgroundColor: "#1e293b", border: "1px solid #334155", borderRadius: "8px" }} />
            <Area type="monotone" dataKey="cpu" stroke="#38bdf8" fill="url(#colorCpu)" name="CPU" />
            <Area type="monotone" dataKey="memory" stroke="#22c55e" fill="url(#colorMem)" name="内存" />
            <Area type="monotone" dataKey="disk" stroke="#f97316" fill="url(#colorDisk)" name="磁盘" />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      {/* 系统信息 */}
      <div style={styles.infoBox}>
        <h2 style={styles.sectionTitle}>系统信息</h2>
        <div style={styles.infoGrid}>
          <InfoItem label="操作系统" value="麒麟高级服务器版 V11" />
          <InfoItem label="CPU 架构" value="LoongArch" />
          <InfoItem label="Agent 版本" value="V1.0" />
          <InfoItem label="运行状态" value="正常" color="#22c55e" />
        </div>
      </div>
    </div>
  );
}

function MetricCard({ title, value, unit, color }) {
  return (
    <div style={styles.card}>
      <h3 style={styles.cardTitle}>{title}</h3>
      <p style={{ ...styles.cardValue, color }}>{value}<span style={styles.cardUnit}>{unit}</span></p>
      <div style={styles.progressBar}>
        <div style={{ ...styles.progressFill, width: `${Math.min(value, 100)}%`, backgroundColor: color }} />
      </div>
    </div>
  );
}

function InfoItem({ label, value, color }) {
  return (
    <div style={styles.infoItem}>
      <span style={styles.infoLabel}>{label}</span>
      <span style={{ ...styles.infoValue, color: color || "#e2e8f0" }}>{value}</span>
    </div>
  );
}

const styles = {
  pageTitle: { fontSize: "28px", fontWeight: "bold", marginBottom: "24px", color: "#f1f5f9" },
  sectionTitle: { fontSize: "18px", fontWeight: "600", marginBottom: "16px", color: "#94a3b8" },
  cardContainer: { display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: "16px", marginBottom: "24px" },
  card: { backgroundColor: "#1e293b", borderRadius: "16px", padding: "24px" },
  cardTitle: { fontSize: "14px", color: "#94a3b8", marginBottom: "8px" },
  cardValue: { fontSize: "36px", fontWeight: "bold", margin: 0 },
  cardUnit: { fontSize: "16px", fontWeight: "normal", marginLeft: "4px", color: "#64748b" },
  progressBar: { height: "6px", backgroundColor: "#334155", borderRadius: "3px", marginTop: "12px" },
  progressFill: { height: "100%", borderRadius: "3px", transition: "width 0.5s ease" },
  chartBox: { backgroundColor: "#1e293b", borderRadius: "16px", padding: "24px", marginBottom: "24px" },
  infoBox: { backgroundColor: "#1e293b", borderRadius: "16px", padding: "24px" },
  infoGrid: { display: "grid", gridTemplateColumns: "repeat(2, 1fr)", gap: "12px" },
  infoItem: { display: "flex", justifyContent: "space-between", padding: "12px 16px", backgroundColor: "#0f172a", borderRadius: "10px" },
  infoLabel: { color: "#94a3b8", fontSize: "14px" },
  infoValue: { fontSize: "14px", fontWeight: "500" },
  alertBox: { backgroundColor: "#ef4444", color: "white", padding: "14px 20px", borderRadius: "12px", marginBottom: "20px", fontWeight: "bold", fontSize: "16px" },
};
