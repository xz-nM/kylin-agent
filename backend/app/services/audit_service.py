import json
from datetime import datetime
from app.database import get_db


def write_audit_log(data: dict):
    """写入审计日志到数据库"""
    try:
        conn = get_db()
        cursor = conn.cursor()

        log_time = data.get("time", str(datetime.now()))
        user = data.get("user", "admin")
        user_input = data.get("input", data.get("user_input", ""))
        llm_output = data.get("llm_output", "")
        command = data.get("command", "")
        risk_level = data.get("risk_level", "low")
        risk_score = data.get("risk_score", 0)
        tool_name = data.get("tool_name", "")
        status = data.get("status", "completed")
        result = data.get("result", "")

        # 如果是嵌套的 final_result
        if "final_result" in data:
            final = data["final_result"]
            llm_output = final.get("analysis", "")
            risk_level = final.get("risk_level", "low")
            result = json.dumps(final.get("execution_results", []), ensure_ascii=False)

        cursor.execute("""
            INSERT INTO audit_log (time, user, input, llm_output, command, risk_level, risk_score,
                                   tool_name, status, result)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (log_time, user, user_input, llm_output, command, risk_level, risk_score,
              tool_name, status, result))

        conn.commit()
        conn.close()
    except Exception as e:
        print(f"审计日志写入失败: {e}")


def get_audit_logs(risk_level: str = None, user: str = None, start_time: str = None,
                   end_time: str = None, page: int = 1, page_size: int = 20) -> dict:
    """查询审计日志"""
    try:
        conn = get_db()
        cursor = conn.cursor()

        conditions = []
        params = []

        if risk_level:
            conditions.append("risk_level = ?")
            params.append(risk_level)
        if user:
            conditions.append("user LIKE ?")
            params.append(f"%{user}%")
        if start_time:
            conditions.append("time >= ?")
            params.append(start_time)
        if end_time:
            conditions.append("time <= ?")
            params.append(end_time)

        where_clause = ""
        if conditions:
            where_clause = "WHERE " + " AND ".join(conditions)

        # 查询总数
        cursor.execute(f"SELECT COUNT(*) FROM audit_log {where_clause}", params)
        total = cursor.fetchone()[0]

        # 分页查询
        offset = (page - 1) * page_size
        cursor.execute(
            f"SELECT * FROM audit_log {where_clause} ORDER BY id DESC LIMIT ? OFFSET ?",
            params + [page_size, offset]
        )
        rows = cursor.fetchall()

        logs = []
        for row in rows:
            logs.append({
                "id": row["id"],
                "time": row["time"],
                "user": row["user"],
                "input": row["input"],
                "llm_output": row["llm_output"],
                "command": row["command"],
                "risk_level": row["risk_level"],
                "risk_score": row["risk_score"],
                "tool_name": row["tool_name"],
                "status": row["status"],
                "result": row["result"]
            })

        conn.close()
        return {
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size,
            "logs": logs
        }
    except Exception as e:
        return {"error": str(e), "logs": []}


def get_audit_statistics() -> dict:
    """获取审计统计信息"""
    try:
        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM audit_log")
        total = cursor.fetchone()[0]

        cursor.execute("""
            SELECT risk_level, COUNT(*) as count
            FROM audit_log GROUP BY risk_level
        """)
        risk_counts = {row["risk_level"]: row["count"] for row in cursor.fetchall()}

        cursor.execute("""
            SELECT DATE(time) as day, COUNT(*) as count
            FROM audit_log
            WHERE time >= DATE('now', '-7 days')
            GROUP BY DATE(time)
            ORDER BY day
        """)
        daily_counts = [{"date": row["day"], "count": row["count"]} for row in cursor.fetchall()]

        conn.close()
        return {
            "total_operations": total,
            "risk_distribution": risk_counts,
            "daily_activity": daily_counts
        }
    except Exception as e:
        return {"error": str(e)}
