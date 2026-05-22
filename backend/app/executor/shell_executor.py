import subprocess
import time

from app.security_guard.command_filter import check_command, validate_command_params
from app.security_guard.risk_engine import calculate_risk


def run_command(command: str, timeout: int = 30) -> dict:
    """安全地执行 shell 命令"""
    start_time = time.time()

    # 1. 安全检查
    cmd_check = check_command(command)
    if cmd_check["blocked"]:
        return {
            "status": "blocked",
            "message": cmd_check.get("reason", "危险命令已阻断"),
            "risk_level": "critical"
        }

    # 2. 参数校验
    param_check = validate_command_params(command)
    if not param_check["safe"]:
        return {
            "status": "blocked",
            "message": f"命令参数不安全: {'; '.join(param_check['issues'])}",
            "risk_level": "high"
        }

    # 3. 风险评分
    risk = calculate_risk(command)

    if risk["risk_level"] == "critical":
        return {
            "status": "blocked",
            "risk": risk,
            "message": "严重风险命令已直接阻断"
        }

    # 4. 执行命令
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout
        )

        elapsed = int((time.time() - start_time) * 1000)

        return {
            "status": "success" if result.returncode == 0 else "error",
            "risk": risk,
            "stdout": result.stdout[:3000],
            "stderr": result.stderr[:1000],
            "returncode": result.returncode,
            "duration_ms": elapsed
        }

    except subprocess.TimeoutExpired:
        return {
            "status": "timeout",
            "message": f"命令执行超时 (>{timeout}s)",
            "risk": risk
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e),
            "risk": risk
        }
