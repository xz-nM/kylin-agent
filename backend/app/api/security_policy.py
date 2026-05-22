from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.database import get_db

router = APIRouter()


class PolicyCreate(BaseModel):
    policy_name: str
    policy_type: str = "whitelist"
    pattern: str
    action: str = "allow"
    enabled: bool = True
    description: str = ""


class PolicyUpdate(BaseModel):
    policy_name: str = None
    policy_type: str = None
    pattern: str = None
    action: str = None
    enabled: bool = None
    description: str = None


@router.get("/security/policies")
def list_policies(policy_type: str = None):
    """获取安全策略列表"""
    conn = get_db()
    cursor = conn.cursor()

    if policy_type:
        cursor.execute(
            "SELECT * FROM security_policies WHERE policy_type = ? ORDER BY id",
            (policy_type,)
        )
    else:
        cursor.execute("SELECT * FROM security_policies ORDER BY id")

    rows = cursor.fetchall()
    policies = []
    for row in rows:
        policies.append({
            "id": row["id"],
            "policy_name": row["policy_name"],
            "policy_type": row["policy_type"],
            "pattern": row["pattern"],
            "action": row["action"],
            "enabled": bool(row["enabled"]),
            "description": row["description"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"]
        })
    conn.close()
    return {"policies": policies, "total": len(policies)}


@router.post("/security/policies")
def create_policy(policy: PolicyCreate):
    """创建安全策略"""
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO security_policies (policy_name, policy_type, pattern, action, enabled, description)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (policy.policy_name, policy.policy_type, policy.pattern,
              policy.action, 1 if policy.enabled else 0, policy.description))
        conn.commit()
        policy_id = cursor.lastrowid
        conn.close()
        return {"status": "success", "id": policy_id, "message": "策略创建成功"}
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/security/policies/{policy_id}")
def update_policy(policy_id: int, policy: PolicyUpdate):
    """更新安全策略"""
    conn = get_db()
    cursor = conn.cursor()

    updates = []
    params = []
    if policy.policy_name is not None:
        updates.append("policy_name = ?")
        params.append(policy.policy_name)
    if policy.policy_type is not None:
        updates.append("policy_type = ?")
        params.append(policy.policy_type)
    if policy.pattern is not None:
        updates.append("pattern = ?")
        params.append(policy.pattern)
    if policy.action is not None:
        updates.append("action = ?")
        params.append(policy.action)
    if policy.enabled is not None:
        updates.append("enabled = ?")
        params.append(1 if policy.enabled else 0)
    if policy.description is not None:
        updates.append("description = ?")
        params.append(policy.description)

    if not updates:
        conn.close()
        return {"status": "no_change"}

    updates.append("updated_at = datetime('now', 'localtime')")
    params.append(policy_id)

    cursor.execute(
        f"UPDATE security_policies SET {', '.join(updates)} WHERE id = ?",
        params
    )
    conn.commit()
    conn.close()
    return {"status": "success", "message": "策略更新成功"}


@router.delete("/security/policies/{policy_id}")
def delete_policy(policy_id: int):
    """删除安全策略"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM security_policies WHERE id = ?", (policy_id,))
    conn.commit()
    conn.close()
    return {"status": "success", "message": "策略已删除"}


@router.get("/security/settings")
def get_security_settings():
    """获取安全设置概览"""
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM risk_rules WHERE enabled = 1")
    active_rules = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM security_policies WHERE enabled = 1")
    active_policies = cursor.fetchone()[0]

    cursor.execute("""
        SELECT risk_level, COUNT(*) as count
        FROM risk_rules WHERE enabled = 1
        GROUP BY risk_level
    """)
    risk_distribution = {row["risk_level"]: row["count"] for row in cursor.fetchall()}

    conn.close()
    return {
        "active_risk_rules": active_rules,
        "active_policies": active_policies,
        "risk_level_distribution": risk_distribution,
        "default_action": "block",
        "require_confirmation": True
    }
