from fastapi import APIRouter
from pydantic import BaseModel

from app.agent.agent_router import run_agent
from app.analyzer.system_analyzer import analyze_system

router = APIRouter()


class ChatRequest(BaseModel):

    message: str

    cpu: float

    memory: float

    disk: float


@router.post("/ai/chat")
def ai_chat(req: ChatRequest):

    try:

        # 系统分析
        analysis_result = analyze_system(
            req.cpu,
            req.memory,
            req.disk
        )

        # 拼接 AI Prompt
        prompt = f"""
用户问题:
{req.message}

当前系统监控数据:

CPU 使用率: {req.cpu}%
内存使用率: {req.memory}%
磁盘使用率: {req.disk}%

系统分析结果:
{analysis_result}
"""

        # AI 分析
        result = run_agent(prompt)

        return result

    except Exception as e:

        return {
            "status": "error",
            "message": str(e)
        }