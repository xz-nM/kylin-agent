from fastapi import APIRouter
from pydantic import BaseModel

from app.agent.agent_router import run_agent
from app.analyzer.system_analyzer import analyze_system
from app.tools.system_tool import get_system_info

router = APIRouter()


class ChatRequest(BaseModel):
    message: str
    cpu: float = 0.0
    memory: float = 0.0
    disk: float = 0.0


@router.post("/ai/chat")
def ai_chat(req: ChatRequest):
    """AI 安全对话接口 — 自动注入系统实时数据"""
    try:
        # 如果前端没传监控数据，自动获取
        if req.cpu == 0 and req.memory == 0 and req.disk == 0:
            try:
                live_data = get_system_info()
                cpu_val = live_data.get("cpu", {}).get("percent", 0)
                mem_val = live_data.get("memory", {}).get("percent", 0)
                disk_val = live_data.get("disk", {}).get("percent", 0)
            except Exception:
                cpu_val, mem_val, disk_val = req.cpu, req.memory, req.disk
        else:
            cpu_val, mem_val, disk_val = req.cpu, req.memory, req.disk

        # 系统安全分析
        analysis_result = analyze_system(cpu_val, mem_val, disk_val)

        # 拼接带安全护栏的 Prompt
        prompt = f"""
用户问题:
{req.message}

⚠️ 安全约束（必须严格遵守）:
- 你是麒麟操作系统安全智能运维 Agent
- 所有写操作需要二次确认，不可直接执行
- 严禁执行 rm -rf、mkfs、dd、shutdown、reboot 等危险命令
- 严禁修改 /etc、/boot、/usr、/bin、/sbin 等系统目录
- 所有命令参数必须通过安全性校验
- 所有操作必须记录审计日志

当前系统监控数据:

CPU 使用率: {cpu_val}%
内存使用率: {mem_val}%
磁盘使用率: {disk_val}%

系统安全分析结果:
{analysis_result}
"""

        result = run_agent(prompt)

        # 附加系统数据到返回结果
        if isinstance(result, dict) and result.get("status") == "success":
            result["system_data"] = {
                "cpu": cpu_val,
                "memory": mem_val,
                "disk": disk_val,
            }

        return result

    except Exception as e:
        return {
            "status": "error",
            "message": str(e),
        }
