import json

from openai import OpenAI
from dotenv import load_dotenv
from app.config import DASHSCOPE_API_KEY
import os

load_dotenv()

client = OpenAI(
    api_key=DASHSCOPE_API_KEY,
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"
)


ANALYSIS_PROMPT = """
你是企业级 Linux 运维专家。

下面是系统检测摘要。

请：

1. 判断系统是否异常
2. 分析可能原因
3. 给出运维建议

要求：

- 使用中文
- 简洁专业
- 不要胡编
- 如果系统正常，请明确说明
"""


def summarize_results(execution_results):

    summary = {}

    for item in execution_results:

        tool = item.get("tool")

        outer_result = item.get("result", {})

        inner_data = outer_result.get("result", {})

        print("tool =", tool)
        print("inner_data =", inner_data)

        if tool == "get_system_info":

            summary["system_info"] = {
                "cpu_percent": inner_data.get("cpu_percent"),
                "memory_percent": inner_data.get("memory_percent"),
                "disk_percent": inner_data.get("disk_percent")
            }

        elif tool == "get_disk_usage":

            summary["disk_usage"] = {
                "percent": inner_data.get("percent")
            }

        elif tool == "get_top_processes":

            summary["top_processes"] = inner_data[:5]

        elif tool == "get_network_connections":

            summary["network_connections_count"] = len(inner_data)

    print("最终summary:")
    print(summary)

    return summary


def ai_analyze(execution_results):

    summary = summarize_results(execution_results)

    print("结构化摘要:")
    print(summary)

    content = json.dumps(
        summary,
        ensure_ascii=False,
        indent=2
    )

    completion = client.chat.completions.create(
        model="qwen-turbo",
        messages=[
            {
                "role": "system",
                "content": ANALYSIS_PROMPT
            },
            {
                "role": "user",
                "content": content
            }
        ]
    )

    return completion.choices[0].message.content