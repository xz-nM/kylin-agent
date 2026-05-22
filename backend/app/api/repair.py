from fastapi import APIRouter
from pydantic import BaseModel

from app.security_guard.command_filter import check_command
from app.executor.shell_executor import run_command
from app.services.audit_service import write_audit_log

router = APIRouter()


class RepairRequest(BaseModel):
    command: str
    confirmed: bool = False
    issue: str = ""


@router.post("/repair/execute")
def execute_repair(req: RepairRequest):
    """执行修复命令"""

    # 第一步：风险分析
    cmd_check = check_command(req.command)
    if cmd_check["blocked"]:
        write_audit_log({
            "input": f"[修复] {req.issue}",
            "command": req.command,
            "risk_level": "critical",
            "status": "blocked",
            "result": cmd_check["reason"]
        })
        return {
            "status": "blocked",
            "message": "危险修复命令已阻止",
            "reason": cmd_check["reason"]
        }

    # 第二步：二次确认
    if not req.confirmed:
        return {
            "status": "waiting_confirmation",
            "message": "请确认是否执行修复命令",
            "command": req.command,
            "issue": req.issue
        }

    # 第三步：执行命令
    result = run_command(req.command)

    # 第四步：审计记录
    write_audit_log({
        "input": f"[修复] {req.issue}",
        "command": req.command,
        "risk_level": result.get("risk", {}).get("risk_level", "medium"),
        "tool_name": "repair",
        "status": result["status"],
        "result": result.get("stdout", "")
    })

    return {
        "status": result["status"],
        "command": req.command,
        "issue": req.issue,
        "result": result.get("stdout", ""),
        "errors": result.get("stderr", ""),
        "risk": result.get("risk", {})
    }
