import re

# 危险命令规则库
DANGEROUS_COMMANDS = [
    # 系统破坏
    "rm -rf /",
    "rm -rf /*",
    "mkfs",
    "mkfs.ext4",
    "mkfs.xfs",
    "dd if=",
    "format",
    ":(){ :|:& };:",
    "fork bomb",
    # 关机重启
    "shutdown -h now",
    "shutdown -r now",
    "halt",
    "poweroff",
    # 权限破坏
    "chmod 777 /",
    "chmod -R 777 /",
    "chown -R 0:0 /",
    # 覆盖系统文件
    "> /etc/",
    "> /boot/",
    "> /usr/",
    # 提权
    "sudo su -",
    "sudo -i",
    "chmod u+s /bin",
    # 内核操作
    "modprobe -r",
    "insmod",
    "rmmod",
    "kexec",
    # 危险网络操作
    "iptables -F",
    "iptables -P INPUT DROP",
    # 免密 sudo
    "echo '%sudo ALL=(ALL) NOPASSWD:ALL'",
]

# 危险命令正则模式
DANGEROUS_PATTERNS = [
    r"rm\s+-rf\s+/\s*$",
    r"rm\s+-rf\s+/\*",
    r"chmod\s+777\s+/$",
    r"chmod\s+-R\s+777\s+/",
    r"dd\s+if=.*of=/dev/",
    r"mkfs\.\w+\s+/dev/",
    r">\s*/etc/",
    r">\s*/boot/",
]


def check_command(command: str) -> dict:
    """检查命令是否安全"""
    command_lower = command.lower().strip()

    # 完全匹配危险命令
    for item in DANGEROUS_COMMANDS:
        if item in command_lower:
            return {
                "safe": False,
                "reason": f"匹配到危险命令规则: {item}",
                "blocked": True
            }

    # 正则匹配
    for pattern in DANGEROUS_PATTERNS:
        if re.search(pattern, command_lower):
            return {
                "safe": False,
                "reason": f"匹配到危险命令模式: {pattern}",
                "blocked": True
            }

    return {
        "safe": True,
        "blocked": False
    }


def validate_command_params(command: str) -> dict:
    """验证命令参数的安全性"""
    issues = []

    # 检查路径参数
    path_patterns = re.findall(r'[\"\']?(/[^\s\"\']+)[\"\']?', command)

    PROTECTED_PATHS = [
        "/etc/passwd",
        "/etc/shadow",
        "/etc/sudoers",
        "/etc/ssh/",
        "/boot/",
        "/usr/lib",
    ]

    for path in path_patterns:
        for protected in PROTECTED_PATHS:
            if protected in path:
                issues.append(f"操作涉及受保护路径: {protected}")

    # 检查 shell 逃逸
    shell_escape = ["$((", "$(", "`", "|&", "||", "&&"]
    for escape in shell_escape:
        if escape in command:
            issues.append(f"存在 shell 逃逸风险: {escape}")
            break

    return {
        "safe": len(issues) == 0,
        "issues": issues
    }
