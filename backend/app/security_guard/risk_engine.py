# 风险等级定义
RISK_LEVELS = {
    "low": {
        "name": "低风险",
        "score_range": (0, 20),
        "description": "查询类操作",
        "action": "auto_execute"  # 自动执行
    },
    "medium": {
        "name": "中风险",
        "score_range": (20, 50),
        "description": "服务重启等操作",
        "action": "need_confirm"  # 需要二次确认
    },
    "high": {
        "name": "高风险",
        "score_range": (50, 80),
        "description": "删除文件等操作",
        "action": "need_approval"  # 需要管理员审批
    },
    "critical": {
        "name": "严重风险",
        "score_range": (80, 100),
        "description": "格式化磁盘等操作",
        "action": "direct_block"  # 直接阻断
    }
}

# 风险关键词评分
RISK_KEYWORDS = {
    "rm": 30,
    "rm -rf": 60,
    "shutdown": 80,
    "reboot": 70,
    "mkfs": 90,
    "format": 85,
    "chmod 777": 50,
    "dd if=": 80,
    "kill -9": 40,
    "pkill": 30,
    "systemctl stop": 25,
    "systemctl restart": 20,
    "service stop": 25,
    "service restart": 20,
    "docker rm": 35,
    "docker rmi": 30,
    "userdel": 50,
    "passwd": 30,
    "iptables -F": 70,
    "ufw disable": 50,
    "> ": 30,
    ">> ": 20,
    "sudo": 15,
}


def calculate_risk(command: str) -> dict:
    """计算命令的风险等级"""
    if not command:
        return {
            "risk_score": 0,
            "risk_level": "low",
            "risk_name": "低风险"
        }

    command_lower = command.lower()
    risk_score = 0

    for keyword, score in RISK_KEYWORDS.items():
        if keyword in command_lower:
            risk_score += score

    # 根据参数增加风险
    if "/etc" in command_lower:
        risk_score += 20
    if "/boot" in command_lower:
        risk_score += 30
    if "/usr" in command_lower:
        risk_score += 20
    if "/dev/" in command_lower:
        risk_score += 40

    # 递归删除标记
    if "-r" in command_lower and "rm" in command_lower:
        risk_score += 20
    if "-f" in command_lower and "rm" in command_lower:
        risk_score += 20

    # 确定风险等级
    risk_level = "low"
    risk_name = "低风险"

    if risk_score >= 80:
        risk_level = "critical"
        risk_name = "严重风险"
    elif risk_score >= 50:
        risk_level = "high"
        risk_name = "高风险"
    elif risk_score >= 20:
        risk_level = "medium"
        risk_name = "中风险"

    return {
        "risk_score": min(risk_score, 100),
        "risk_level": risk_level,
        "risk_name": risk_name,
        "action": RISK_LEVELS[risk_level]["action"]
    }
