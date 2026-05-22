from fastapi import APIRouter
from pydantic import BaseModel

from app.security_guard.command_filter import check_command
from app.executor.shell_executor import run_command

router = APIRouter()


class CommandRequest(BaseModel):
    command: str
    confirmed: bool = False


@router.post("/execute")
def execute_command(req: CommandRequest):
    """执行命令（带安全防护）"""
    result = run_command(req.command)

    if result["status"] == "blocked":
        return {
            "status": "blocked",
            "message": result["message"],
            "risk_level": result.get("risk_level", "high")
        }

    if result["risk"]["risk_level"] == "medium" and not req.confirmed:
        return {
            "status": "need_confirmation",
            "message": "中风险操作需要确认",
            "command": req.command,
            "risk": result["risk"]
        }

    return {
        "status": result["status"],
        "command": req.command,
        "risk": result.get("risk", {}),
        "result": result.get("stdout", ""),
        "errors": result.get("stderr", "")
    }
