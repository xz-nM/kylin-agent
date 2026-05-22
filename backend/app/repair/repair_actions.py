def suggest_repair(execution_results):
    """根据执行结果生成修复建议"""
    repairs = []

    for item in execution_results:
        tool = item.get("tool")
        result = item.get("result", {})
        data = result.get("result", {}) if isinstance(result, dict) else {}

        if tool == "get_system_info":
            cpu = data.get("cpu", {}).get("percent", 0) if isinstance(data.get("cpu"), dict) else data.get("cpu_percent", 0)
            memory = data.get("memory", {}).get("percent", 0) if isinstance(data.get("memory"), dict) else data.get("memory_percent", 0)
            disk = data.get("disk", {}).get("percent", 0) if isinstance(data.get("disk"), dict) else data.get("disk_percent", 0)

            if cpu > 80:
                repairs.append({
                    "issue": "CPU 占用过高",
                    "suggestion": "检查高 CPU 进程，考虑重启异常进程",
                    "command": "ps aux --sort=-%cpu | head -10",
                    "risk": "low",
                    "auto_fix": False
                })

            if memory > 85:
                repairs.append({
                    "issue": "内存占用过高",
                    "suggestion": "检查内存泄漏，释放高内存进程",
                    "command": "ps aux --sort=-%mem | head -10",
                    "risk": "low",
                    "auto_fix": False
                })

            if disk > 90:
                repairs.append({
                    "issue": "磁盘空间不足",
                    "suggestion": "清理临时文件和过期日志",
                    "command": "journalctl --vacuum-time=3d",
                    "risk": "medium",
                    "auto_fix": True
                })

        elif tool == "get_zombie_processes":
            zombies = data.get("zombies", [])
            if zombies:
                pids = [z["pid"] for z in zombies[:5]]
                repairs.append({
                    "issue": f"检测到 {len(zombies)} 个僵尸进程",
                    "suggestion": "尝试终止僵尸进程的父进程",
                    "command": f"kill -9 {' '.join(pids)} 2>/dev/null; wait",
                    "risk": "medium",
                    "auto_fix": False
                })

        elif tool == "get_service_status":
            active = data.get("active", "")
            service = data.get("service", "")
            if active and active != "active" and active != "running":
                repairs.append({
                    "issue": f"服务 {service} 状态异常: {active}",
                    "suggestion": f"尝试重启 {service}",
                    "command": f"systemctl restart {service}",
                    "risk": "medium",
                    "auto_fix": False
                })

    return repairs
