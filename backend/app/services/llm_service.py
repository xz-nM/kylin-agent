import os
import json
from openai import OpenAI
from app.config import DASHSCOPE_API_KEY

client = OpenAI(
    api_key=DASHSCOPE_API_KEY,
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"
)

TOOLS_PROMPT = """
你是 Linux 安全运维 Agent。

你可以调用以下工具：

1. get_system_info
作用：获取系统状态

2. get_top_processes
作用：查看高CPU进程

3. get_disk_usage
作用：查看磁盘占用

4. get_network_connections
作用：查看网络连接

如果问题复杂，
你可以规划多个步骤。

你必须返回 JSON：

{
    "tasks": [
        {
            "tool": "tool_name",
            "args": {}
        }
    ]
}

不要输出解释。
"""

def plan_task(user_message: str):

    completion = client.chat.completions.create(
        model="qwen-turbo",
        messages=[
            {
                "role": "system",
                "content": TOOLS_PROMPT
            },
            {
                "role": "user",
                "content": user_message
            }
        ]
    )

    print("完整LLM返回:")
    print(completion)

    if not completion:
        return {
            "tasks": [],
            "error": "LLM返回为空"
        }

    if not completion.choices:
        return {
            "tasks": [],
            "error": "choices为空"
        }

    if not completion.choices[0].message:
        return {
            "tasks": [],
            "error": "message为空"
        }

    content = completion.choices[0].message.content

    print("LLM返回:")
    print(content)

    content = content.replace("```json", "")
    content = content.replace("```", "")
    content = content.strip()

    try:

        data = json.loads(content)

        if "tasks" not in data:

            data = {
                "tasks": [data]
            }

        return data

    except Exception as e:

        return {
            "tasks": [],
            "error": str(e),
            "raw_content": content
        }