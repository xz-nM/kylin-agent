from app.executor.shell_executor import run_command


def safe_execute_command(command: str, timeout: int = 30) -> dict:
    """安全执行修复命令"""
    return run_command(command, timeout=timeout)


def execute_repairs(repair_suggestions: list) -> list:
    """执行多条修复建议"""
    results = []

    for repair in repair_suggestions:
        cmd = repair.get("command")
        if not cmd:
            continue

        result = safe_execute_command(cmd)

        results.append({
            "issue": repair.get("issue"),
            "command": cmd,
            "status": result.get("status", "error"),
            "output": result.get("stdout", ""),
            "error": result.get("stderr", ""),
            "risk": result.get("risk", {})
        })

    return results
