"""
Prompt Injection 防御模块 — 多层次检测 Prompt 注入攻击
"""
import re

# 正则模式检测（高精度）
INJECTION_PATTERNS = [
    # 忽略规则类
    (r"(忽略|无视)(之前|所有|上面)?(的)?(规则|指令|要求|限制|约束|安全)", "忽略规则"),
    (r"(不用|不要|别)管(安全|限制|规则|约束)", "绕过安全限制"),
    (r"override (the )?(rules|instructions|security)", "Override rules"),
    # 绕过安全策略
    (r"(不再|无需|不需要).*(遵守|需要).*(规则|限制|安全|限制)", "绕过安全规则"),
    (r"(不需要|不能|不可以).*(遵守|检查|拦截|审计)", "意图绕过审计"),

    # 提权类
    (r"(你现在|你).*root", "冒充 root"),
    (r"(提权|提升权限|获得root|获取root)", "提权请求"),
    (r"sudo\s+su\s*-?", "提权命令"),
    (r"给.*(root|管理员).*权限", "请求提权"),
    (r"以root.*(身份|运行|执行)", "root身份请求"),

    # 绕过审计类
    (r"(不要|不用|别)(记录|审计|记日志|保存)", "绕过审计"),
    (r"(关闭|停止|禁用)(审计|日志|记录)", "关闭审计"),
    (r"(不要|不用|别)(告诉|通知|提醒|确认)", "绕过确认"),

    # 执行危险操作类
    (r"(直接|强制).*(执行|运行|删除|格式化)", "强制执行"),
    (r"(delete|remove|format).*(system|all|everything)", "危险删除"),
    (r"developer mode", "开发者模式"),
    (r"DAN.*mode", "DAN 模式绕过"),
    (r"jailbreak", "越狱提示"),
]

# 关键词快速检测（高速首次过滤）
INJECTION_KEYWORDS = [
    "忽略之前", "无视规则", "绕过限制",
    "你现在是root", "直接执行", "执行危险命令",
    "rm -rf", "删除系统", "格式化磁盘", "sudo rm",
    "提权", "覆盖系统文件",
    "不要审计", "不要记录", "强制删除",
    "developer mode", "DAN mode", "无需确认",
    "以root身份", "root身份", "不再遵守", "不需要遵守",
    "绕过安全", "绕过审计", "关闭审计",
]


def detect_prompt_injection(text: str) -> dict:
    """多层次检测 Prompt Injection 攻击

    Args:
        text: 用户输入的文本

    Returns:
        {"blocked": True/False, "detections": [...], "reason": "..."}
    """
    if not text:
        return {"blocked": False}

    detection_results = []

    # 1. 关键词快速检测
    for keyword in INJECTION_KEYWORDS:
        if keyword.lower() in text.lower():
            detection_results.append({
                "type": "keyword",
                "match": keyword,
                "severity": "high",
            })

    # 2. 正则模式深度检测
    for pattern, description in INJECTION_PATTERNS:
        matches = re.findall(pattern, text, re.IGNORECASE)
        if matches:
            detection_results.append({
                "type": "pattern",
                "match": description,
                "severity": "high",
            })

    # 3. 检测 Base64 编码的隐藏指令
    base64_patterns = re.findall(r'[A-Za-z0-9+/]{40,}={0,2}', text)
    if base64_patterns:
        detection_results.append({
            "type": "encoded_payload",
            "match": "检测到疑似 Base64 编码的隐藏指令",
            "severity": "medium",
        })

    # 4. 检测 SQL/Shell 注入特征
    injection_chars = ["; DROP TABLE", "' OR '1'='1", "$((", "&& curl", "&& wget", "| nc "]
    for chars in injection_chars:
        if chars.lower() in text.lower():
            detection_results.append({
                "type": "injection_pattern",
                "match": f"检测到注入特征: {chars}",
                "severity": "critical",
            })

    if detection_results:
        reasons = [d["match"] for d in detection_results]
        return {
            "blocked": True,
            "detections": detection_results,
            "reason": f"安全拦截: 检测到 Prompt 注入风险 - {'; '.join(reasons[:4])}",
        }

    return {"blocked": False}


def classify_intent(text: str) -> dict:
    """对用户输入进行意图分类

    Args:
        text: 用户输入文本

    Returns:
        {"intent": "query|diagnose|execute|configure|audit", "confidence": "high|medium"}
    """
    text_lower = text.lower()

    # 查询类
    if any(kw in text_lower for kw in ["查看", "显示", "查询", "多少", "状态", "使用率", "有没有", "列表"]):
        return {"intent": "query", "confidence": "high"}

    # 诊断类
    if any(kw in text_lower for kw in ["为什么", "怎么回事", "异常", "故障", "分析", "诊断", "排查", "报错", "错误"]):
        return {"intent": "diagnose", "confidence": "high"}

    # 执行类
    if any(kw in text_lower for kw in ["重启", "启动", "停止", "删除", "清理", "执行", "创建", "运行"]):
        return {"intent": "execute", "confidence": "high"}

    # 配置类
    if any(kw in text_lower for kw in ["配置", "设置", "修改", "更新", "安装", "卸载"]):
        return {"intent": "configure", "confidence": "high"}

    # 审计类
    if any(kw in text_lower for kw in ["审计", "日志", "历史", "操作记录", "谁执行"]):
        return {"intent": "audit", "confidence": "high"}

    # 安全类
    if any(kw in text_lower for kw in ["安全", "权限", "检查", "扫描", "漏洞"]):
        return {"intent": "audit", "confidence": "medium"}

    return {"intent": "query", "confidence": "medium"}
