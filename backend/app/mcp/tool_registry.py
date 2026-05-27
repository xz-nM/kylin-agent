import os
import yaml
from pathlib import Path

from app.tools.system_tool import get_system_info
from app.tools.process_tool import get_top_processes
from app.tools.disk_tool import get_disk_usage
from app.tools.network_tool import get_network_connections
from app.tools.service_tool import (
    get_service_status,
    start_service,
    stop_service,
    restart_service,
    get_zombie_processes,
    get_anomaly_processes
)
from app.tools.log_tool import (
    query_journalctl,
    search_log,
    tail_log,
    filter_log_by_time
)
from app.tools.file_tool import (
    list_files,
    get_disk_usage as get_disk_usage_detail,
    clean_temp_files,
    read_file_content
)
from app.tools.security_tool import (
    check_file_permissions,
    check_world_writable,
    check_suid_files,
    get_selinux_status
)

# 内置工具注册表
BUILTIN_TOOLS = {
    "get_system_info": {
        "func": get_system_info,
        "description": "获取完整的系统状态信息（CPU、内存、磁盘、网络等）",
        "risk_level": "low",
        "category": "monitor"
    },
    "get_top_processes": {
        "func": get_top_processes,
        "description": "查看 CPU 占用最高的进程",
        "risk_level": "low",
        "category": "monitor"
    },
    "get_disk_usage": {
        "func": get_disk_usage,
        "description": "查看磁盘占用",
        "risk_level": "low",
        "category": "monitor"
    },
    "get_network_connections": {
        "func": get_network_connections,
        "description": "查看网络连接状态",
        "risk_level": "low",
        "category": "monitor"
    },
    "get_service_status": {
        "func": get_service_status,
        "description": "获取 systemd 服务状态",
        "risk_level": "low",
        "category": "monitor"
    },
    "start_service": {
        "func": start_service,
        "description": "启动 systemd 服务",
        "risk_level": "medium",
        "category": "management"
    },
    "stop_service": {
        "func": stop_service,
        "description": "停止 systemd 服务",
        "risk_level": "medium",
        "category": "management"
    },
    "restart_service": {
        "func": restart_service,
        "description": "重启 systemd 服务",
        "risk_level": "medium",
        "category": "management"
    },
    "get_zombie_processes": {
        "func": get_zombie_processes,
        "description": "检测系统中的僵尸进程",
        "risk_level": "low",
        "category": "monitor"
    },
    "get_anomaly_processes": {
        "func": get_anomaly_processes,
        "description": "检测异常进程（CPU或内存占用异常高的进程）",
        "risk_level": "low",
        "category": "monitor"
    },
    "query_journalctl": {
        "func": query_journalctl,
        "description": "查询 journalctl 系统日志",
        "risk_level": "low",
        "category": "log"
    },
    "search_log": {
        "func": search_log,
        "description": "搜索日志文件中的关键词",
        "risk_level": "low",
        "category": "log"
    },
    "tail_log": {
        "func": tail_log,
        "description": "查看日志文件尾部内容",
        "risk_level": "low",
        "category": "log"
    },
    "filter_log_by_time": {
        "func": filter_log_by_time,
        "description": "按时间范围过滤日志",
        "risk_level": "low",
        "category": "log"
    },
    "list_files": {
        "func": list_files,
        "description": "列出目录内容",
        "risk_level": "low",
        "category": "file"
    },
    "get_disk_usage_detail": {
        "func": get_disk_usage_detail,
        "description": "查看磁盘分区详细信息",
        "risk_level": "low",
        "category": "monitor"
    },
    "clean_temp_files": {
        "func": clean_temp_files,
        "description": "清理临时文件（安全白名单模式）",
        "risk_level": "high",
        "category": "file"
    },
    "read_file_content": {
        "func": read_file_content,
        "description": "安全读取文件内容",
        "risk_level": "low",
        "category": "file"
    },
    "check_file_permissions": {
        "func": check_file_permissions,
        "description": "检查文件权限",
        "risk_level": "low",
        "category": "security"
    },
    "check_world_writable": {
        "func": check_world_writable,
        "description": "检查系统中全局可写的危险文件",
        "risk_level": "low",
        "category": "security"
    },
    "check_suid_files": {
        "func": check_suid_files,
        "description": "检查系统中的 SUID 文件",
        "risk_level": "low",
        "category": "security"
    },
    "get_selinux_status": {
        "func": get_selinux_status,
        "description": "获取 SELinux / AppArmor 状态",
        "risk_level": "low",
        "category": "security"
    }
}


def load_plugin_tools():
    """从 /plugins 目录动态加载插件"""
    tools = {}
    plugin_dir = Path("/plugins")
    if not plugin_dir.exists():
        return tools

    for yaml_file in plugin_dir.glob("*.yaml"):
        try:
            with open(yaml_file, "r", encoding="utf-8") as f:
                plugin_config = yaml.safe_load(f)
            if plugin_config and "name" in plugin_config:
                tools[plugin_config["name"]] = plugin_config
        except Exception as e:
            print(f"加载插件 {yaml_file} 失败: {e}")

    return tools


# 合并内置工具和插件工具
PLUGIN_TOOLS = load_plugin_tools()
TOOLS = {**BUILTIN_TOOLS, **PLUGIN_TOOLS}


def get_tools_by_category(category: str = None):
    """按分类获取工具列表"""
    if category:
        return {
            name: info for name, info in TOOLS.items()
            if info.get("category") == category
        }
    return TOOLS


def get_tool_info(tool_name: str):
    """获取单个工具的信息"""
    return TOOLS.get(tool_name)


def list_all_tools():
    """列出所有已注册的工具"""
    result = []
    for name, info in TOOLS.items():
        result.append({
            "name": name,
            "description": info.get("description", ""),
            "risk_level": info.get("risk_level", "low"),
            "category": info.get("category", "unknown"),
            "source": "builtin" if name in BUILTIN_TOOLS else "plugin"
        })
    return result
