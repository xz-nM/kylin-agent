from app.tools.system_tool import get_system_info


def route_task(intent: str):

    info = get_system_info()

    if intent == "get_cpu":

        return {
            "cpu_percent": info["cpu_percent"]
        }

    if intent == "get_memory":

        return {
            "memory_percent": info["memory_percent"]
        }

    if intent == "get_disk":

        return {
            "disk_percent": info["disk_percent"]
        }

    if intent == "get_system":

        return info

    return {
        "message": "无法识别意图"
    }