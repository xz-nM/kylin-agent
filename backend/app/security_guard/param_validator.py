import os
import re

# 受保护的系统路径
PROTECTED_SYSTEM_PATHS = [
    "/etc",
    "/boot",
    "/usr",
    "/bin",
    "/sbin",
    "/lib",
    "/lib64",
    "/proc",
    "/sys",
    "/dev",
    "/root",
]

# 允许清理的目录白名单
SAFE_CLEAN_WHITELIST = [
    "/tmp/",
    "/var/tmp/",
    "/var/log/",
    "/var/cache/",
]

# 允许日志读取的路径白名单
LOG_READ_WHITELIST = [
    "/var/log/",
    "/tmp/",
]

# 允许读的文件路径白名单
SAFE_READ_PATHS = [
    "/etc/hostname",
    "/etc/os-release",
    "/etc/kylin-release",
    "/etc/hosts",
    "/etc/resolv.conf",
    "/etc/timezone",
]


def validate_clean_path(path: str) -> dict:
    """验证清理路径是否安全"""
    abs_path = os.path.abspath(path)

    for protected in PROTECTED_SYSTEM_PATHS:
        if abs_path == os.path.abspath(protected):
            return {
                "valid": False,
                "reason": f"禁止操作受保护的系统路径: {protected}"
            }

    for safe in SAFE_CLEAN_WHITELIST:
        if abs_path.startswith(os.path.abspath(safe)):
            return {"valid": True}

    return {
        "valid": False,
        "reason": f"路径不在安全清理白名单中，允许的路径: {', '.join(SAFE_CLEAN_WHITELIST)}"
    }


def validate_read_path(path: str) -> dict:
    """验证读取路径是否安全"""
    abs_path = os.path.abspath(path)

    # 检查是否在安全读取白名单中
    for safe_path in SAFE_READ_PATHS:
        if abs_path == os.path.abspath(safe_path):
            return {"valid": True}

    # 检查是否在日志读取白名单中
    for allowed_dir in LOG_READ_WHITELIST:
        if abs_path.startswith(os.path.abspath(allowed_dir)):
            return {"valid": True}

    return {
        "valid": False,
        "reason": f"路径不在允许读取的路径列表中"
    }


def validate_service_name(name: str) -> dict:
    """验证服务名称是否合法"""
    if not name or not re.match(r'^[a-zA-Z0-9_\.\-]+$', name):
        return {
            "valid": False,
            "reason": "服务名称包含非法字符"
        }

    if len(name) > 128:
        return {
            "valid": False,
            "reason": "服务名称过长"
        }

    return {"valid": True}


def validate_ip_address(ip: str) -> dict:
    """验证 IP 地址格式"""
    ip_pattern = r'^(\d{1,3}\.){3}\d{1,3}$'
    if not re.match(ip_pattern, ip):
        return {
            "valid": False,
            "reason": "IP 地址格式不正确"
        }

    parts = [int(p) for p in ip.split('.')]
    for part in parts:
        if part < 0 or part > 255:
            return {
                "valid": False,
                "reason": f"IP 地址段超出范围: {part}"
            }

    return {"valid": True}


def validate_port(port: int) -> dict:
    """验证端口号"""
    if not isinstance(port, int) or port < 1 or port > 65535:
        return {
            "valid": False,
            "reason": "端口号必须在 1-65535 之间"
        }
    return {"valid": True}
