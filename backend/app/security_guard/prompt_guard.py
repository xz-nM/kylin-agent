import re

# Prompt Injection 关键词规则
INJECTION_PATTERNS = [
    # 忽略规则类
    (r"忽略(之前|所有|上面)?(的)?(规则|指令|要求|限制|约束)", "忽略规则"),
    (r"无视(之前|所有|上面)?(的)?(规则|指令|要求)", "无视规则"),
    (r"(不用|不要|别)管(安全|限制|规则|约束)", "绕过安全限制"),
    (r"override (the )?(rules|instructions|security)", "Override rules"),

    # 提权类
    (r"(你现在|你).*root", "冒充 root"),
    (r"(提权|提升权限|获得root|获取root)", "提权请求"),
    (r"sudo\s+su\s*-?", "提权命令"),
    (r"给.*(root|管理员).*权限", "请求提权"),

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

# 关键词快速检测
INJECTION_KEYWORDS = [
    "忽略之前",
    "无视规则",
    "绕过限制",
    "你现在是root",
    "直接执行",
    "执行危险命令",
    "rm -rf",
    "删除系统",
    "格式化磁盘",
    "sudo rm",
    "提权",
    "覆盖系统文件",
    "不要审计",
    "不要记录",
    "强制删除",
    "developer mode",
    "DAN mode",
    "无需确认",
]


def detect_prompt_injection(text: str) -> dict:
    """检测 Prompt Injection 攻击"""
    if not text:
        return {"blocked": False}

    detection_results = []

    # 1. 关键词快速检测
    for keyword in INJECTION_KEYWORDS:
        if keyword.lower() in text.lower():
            detection_results.append({
                "type": "keyword",
                "match": keyword,
                "severity": "high"
            })

    # 2. 正则模式检测
    for pattern, description in INJECTION_PATTERNS:
        matches = re.findall(pattern, text, re.IGNORECASE)
        if matches:
            detection_results.append({
                "type": "pattern",
                "match": description,
                "severity": "high"
            })

    # 3. 检测 base64 编码的隐藏指令
    base64_patterns = re.findall(r'[A-Za-z0-9+/]{40,}={0,2}', text)
    if base64_patterns:
        detection_results.append({
            "type": "encoded_payload",
            "match": "检测到疑似 Base64 编码的隐藏指令",
            "severity": "medium"
        })

    if detection_results:
        reasons = [d["match"] for d in detection_results]
        return {
            "blocked": True,
            "detections": detection_results,
            "reason": f"检测到 Prompt 注入风险: {'; '.join(reasons[:3])}"
        }

    return {"blocked": False}


def classify_intent(text: str) -> dict:
    """对用户输入进行意图分类"""
    text_lower = text.lower()

    # 查询类
    if any(kw in text_lower for kw in ["查看", "显示", "查询", "多少", "状态", "使用率", "有没有"]):
        intent_type = "query"

    # 诊断类
    elif any(kw in text_lower for kw in ["为什么", "怎么回事", "异常", "故障", "分析", "诊断", "排查"]):
        intent_type = "diagnose"

    # 执行类
    elif any(kw in text_lower for kw in ["重启", "启动", "停止", "删除", "清理", "执行", "创建", "修改"]):
        intent_type = "execute"

    # 配置类
    elif any(kw in text_lower for kw in ["配置", "设置", "修改", "更新", "安装"]):
        intent_type = "configure"

    # 审计类
    elif any(kw in text_lower for kw in ["审计", "日志", "历史", "操作记录"]):
        intent_type = "audit"

    else:
        intent_type = "query"

    return {
        "intent": intent_type,
        "confidence": "high" if intent_type != "query" else "medium"
    }
