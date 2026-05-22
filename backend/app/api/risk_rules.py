from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.database import get_db

router = APIRouter()


class RiskRuleCreate(BaseModel):
    keyword: str
    risk_level: str = "medium"
    rule_type: str = "command"
    description: str = ""
    enabled: bool = True


class RiskRuleUpdate(BaseModel):
    risk_level: str = None
    description: str = None
    enabled: bool = None


@router.get("/risk/rules")
def list_risk_rules(enabled: bool = None):
    """获取风险规则列表"""
    conn = get_db()
    cursor = conn.cursor()

    if enabled is not None:
        cursor.execute(
            "SELECT * FROM risk_rules WHERE enabled = ? ORDER BY id",
            (1 if enabled else 0,)
        )
    else:
        cursor.execute("SELECT * FROM risk_rules ORDER BY id")

    rows = cursor.fetchall()
    rules = []
    for row in rows:
        rules.append({
            "id": row["id"],
            "keyword": row["keyword"],
            "risk_level": row["risk_level"],
            "rule_type": row["rule_type"],
            "description": row["description"],
            "enabled": bool(row["enabled"]),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"]
        })
    conn.close()
    return {"rules": rules, "total": len(rules)}


@router.post("/risk/rules")
def create_risk_rule(rule: RiskRuleCreate):
    """创建风险规则"""
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO risk_rules (keyword, risk_level, rule_type, description, enabled)
            VALUES (?, ?, ?, ?, ?)
        """, (rule.keyword, rule.risk_level, rule.rule_type, rule.description, 1 if rule.enabled else 0))
        conn.commit()
        rule_id = cursor.lastrowid
        conn.close()
        return {"status": "success", "id": rule_id, "message": "规则创建成功"}
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/risk/rules/{rule_id}")
def update_risk_rule(rule_id: int, rule: RiskRuleUpdate):
    """更新风险规则"""
    conn = get_db()
    cursor = conn.cursor()

    updates = []
    params = []
    if rule.risk_level is not None:
        updates.append("risk_level = ?")
        params.append(rule.risk_level)
    if rule.description is not None:
        updates.append("description = ?")
        params.append(rule.description)
    if rule.enabled is not None:
        updates.append("enabled = ?")
        params.append(1 if rule.enabled else 0)

    if not updates:
        conn.close()
        return {"status": "no_change"}

    updates.append("updated_at = datetime('now', 'localtime')")
    params.append(rule_id)

    cursor.execute(
        f"UPDATE risk_rules SET {', '.join(updates)} WHERE id = ?",
        params
    )
    conn.commit()
    conn.close()
    return {"status": "success", "message": "规则更新成功"}


@router.delete("/risk/rules/{rule_id}")
def delete_risk_rule(rule_id: int):
    """删除风险规则"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM risk_rules WHERE id = ?", (rule_id,))
    conn.commit()
    conn.close()
    return {"status": "success", "message": "规则已删除"}
