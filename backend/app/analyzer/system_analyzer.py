def analyze_system(cpu, memory, disk):

    issues = []
    suggestions = []
    repair_commands = []

    risk_level = "normal"

    # CPU
    if cpu > 90:

        risk_level = "critical"

        issues.append("CPU 使用率过高")

        suggestions.append("检查高 CPU 进程")

        repair_commands.append("tasklist")

    # Memory
    if memory > 85:

        risk_level = "warning"

        issues.append("内存占用过高")

        suggestions.append("关闭高内存程序")

        repair_commands.append("tasklist")

    # Disk
    if disk > 95:

        risk_level = "critical"

        issues.append("磁盘空间不足")

        suggestions.append("清理磁盘日志文件")

        repair_commands.append("cleanmgr")

    return {
        "risk_level": risk_level,
        "issues": issues,
        "suggestions": suggestions,
        "repair_commands": repair_commands
    }