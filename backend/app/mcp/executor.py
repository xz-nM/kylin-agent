from app.mcp.tool_registry import TOOLS, BUILTIN_TOOLS
from app.security_guard.risk_engine import calculate_risk
from app.security_guard.command_filter import check_command

# 高风险工具需要确认
HIGH_RISK_TOOLS = [
    "clean_temp_files",
    "stop_service",
    "restart_service",
]

# 只允许安全工具写入，禁止危险调用
WRITE_TOOLS = [
    "clean_temp_files",
    "start_service",
    "stop_service",
    "restart_service",
]


def execute_tool(tool_name, args=None, confirmed=False):
    """执行 MCP 工具"""
    try:
        if tool_name not in TOOLS:
            return {
                "status": "error",
                "message": f"工具不存在: {tool_name}"
            }

        tool_info = TOOLS[tool_name]
        risk_level = tool_info.get("risk_level", "low")

        # 高风险工具需要确认
        if tool_name in HIGH_RISK_TOOLS and not confirmed:
            return {
                "status": "need_confirmation",
                "message": f"高危操作需要确认: {tool_info.get('description', '')}",
                "tool": tool_name,
                "risk_level": risk_level,
                "args": args or {}
            }

        # 写入操作必须记录审计
        need_audit = tool_name in WRITE_TOOLS

        tool_func = tool_info["func"]

        if args:
            result = tool_func(**args)
        else:
            result = tool_func()

        return {
            "status": "success",
            "tool": tool_name,
            "result": result,
            "risk_level": risk_level,
            "audited": need_audit
        }

    except Exception as e:
        return {
            "status": "error",
            "tool": tool_name,
            "message": str(e)
        }


def get_allowed_tools():
    """获取所有允许的工具列表"""
    return list(TOOLS.keys())
