def parse_intent(message: str):

    message = message.lower()

    if "cpu" in message:
        return "get_cpu"

    if "内存" in message:
        return "get_memory"

    if "磁盘" in message:
        return "get_disk"

    if "系统" in message:
        return "get_system"

    return "chat"