from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.mcp.tool_registry import list_all_tools, get_tools_by_category, TOOLS

router = APIRouter()


@router.get("/mcp/tools")
def list_mcp_tools(category: str = None):
    """列出 MCP 工具"""
    if category:
        tools = get_tools_by_category(category)
    else:
        tools = list_all_tools()

    # 按分类组织
    categories = {}
    for tool in tools if isinstance(tools, list) else tools.values():
        if isinstance(tools, dict):
            tool_info = {
                "name": tool.get("name", ""),
                "description": tool.get("description", ""),
                "risk_level": tool.get("risk_level", "low"),
                "category": tool.get("category", "unknown")
            }
        else:
            tool_info = tool

        cat = tool_info.get("category", "other")
        if cat not in categories:
            categories[cat] = []
        categories[cat].append(tool_info)

    return {
        "total": len(tools),
        "categories": categories
    }


@router.get("/mcp/tools/{tool_name}")
def get_tool_detail(tool_name: str):
    """获取单个工具详情"""
    if tool_name not in TOOLS:
        raise HTTPException(status_code=404, detail=f"工具 {tool_name} 不存在")

    info = TOOLS[tool_name]
    return {
        "name": tool_name,
        "description": info.get("description", ""),
        "risk_level": info.get("risk_level", "low"),
        "category": info.get("category", "unknown"),
    }


@router.post("/mcp/register")
def register_plugin(plugin: dict):
    """MCP 插件注册接口"""
    name = plugin.get("name")
    if not name:
        raise HTTPException(status_code=400, detail="插件名称不能为空")

    TOOLS[name] = {
        "func": None,
        "description": plugin.get("description", ""),
        "risk_level": plugin.get("risk_level", "low"),
        "category": plugin.get("category", "custom"),
    }

    return {
        "status": "success",
        "message": f"插件 {name} 注册成功",
        "tool": TOOLS[name]
    }


@router.post("/mcp/execute")
def execute_mcp_tool(req: dict):
    """MCP Tool 调用接口"""
    from app.mcp.executor import execute_tool

    tool_name = req.get("tool_name")
    args = req.get("args", {})
    confirmed = req.get("confirmed", False)

    if not tool_name:
        raise HTTPException(status_code=400, detail="tool_name 不能为空")

    result = execute_tool(tool_name, args, confirmed=confirmed)
    return result
