from app.services.llm_service import plan_task
from app.mcp.executor import execute_tool
from app.services.ai_analyzer import ai_analyze
from app.repair.repair_actions import suggest_repair
from app.services.audit_service import write_audit_log
from app.security_guard.prompt_guard import detect_prompt_injection, classify_intent


def run_agent(user_message: str):
    """运行 AI Agent 主流程"""
    # 1. Prompt Injection 检测
    guard_result = detect_prompt_injection(user_message)
    if guard_result["blocked"]:
        write_audit_log({
            "user_input": user_message,
            "risk_level": "critical",
            "status": "blocked",
            "result": guard_result["reason"]
        })
        return {
            "status": "blocked",
            "analysis": f"⚠️ 安全拦截: {guard_result['reason']}",
            "risk_level": "critical",
            "repair_suggestions": [],
            "execution_results": []
        }

    # 2. 意图分类
    intent_info = classify_intent(user_message)

    # 3. AI 任务规划
    plan = plan_task(user_message)
    tasks = plan.get("tasks", [])

    if not tasks:
        return {
            "status": "error",
            "analysis": "无法理解您的需求，请更详细地描述问题",
            "risk_level": "low",
            "intent": intent_info,
            "repair_suggestions": [],
            "execution_results": []
        }

    # 4. 执行工具
    execution_results = []
    for task in tasks:
        tool_name = task.get("tool")
        args = task.get("args", {})

        result = execute_tool(tool_name, args)
        execution_results.append({
            "tool": tool_name,
            "args": args,
            "result": result
        })

        # 如果工具需要确认，暂停并返回
        if result.get("status") == "need_confirmation":
            return {
                "status": "need_confirmation",
                "analysis": f"需要您确认高危操作: {result.get('message', '')}",
                "risk_level": result.get("risk_level", "high"),
                "tool": tool_name,
                "args": args,
                "execution_results": execution_results,
                "repair_suggestions": []
            }

    # 5. AI 分析
    analysis_text = ai_analyze(execution_results)

    # 6. 修复建议
    repair_suggestions = suggest_repair(execution_results)

    # 7. 风险等级判断
    risk_level = "low"
    analysis_lower = str(analysis_text).lower()
    if ("error" in analysis_lower or "failed" in analysis_lower
            or "异常" in analysis_text or "攻击" in analysis_text
            or "危险" in analysis_text):
        risk_level = "high"
    elif ("warning" in analysis_lower or "高占用" in analysis_text
          or "风险" in analysis_text):
        risk_level = "medium"

    final_result = {
        "status": "success",
        "analysis": analysis_text,
        "risk_level": risk_level,
        "intent": intent_info,
        "execution_results": execution_results,
        "repair_suggestions": repair_suggestions
    }

    # 8. 审计日志
    write_audit_log({
        "user_input": user_message,
        "final_result": final_result
    })

    return final_result
