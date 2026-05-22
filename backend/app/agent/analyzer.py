def analyze_results(results):

    analysis = []

    for item in results:

        tool = item["tool"]

        result = item["result"]

        if tool == "get_system_info":

            data = result.get("result", {})

            cpu = data.get("cpu_percent", 0)

            memory = data.get("memory_percent", 0)

            if cpu > 80:

                analysis.append(
                    f"CPU占用较高: {cpu}%"
                )

            if memory > 80:

                analysis.append(
                    f"内存占用较高: {memory}%"
                )

        if tool == "get_disk_usage":

            data = result.get("result", {})

            percent = data.get("percent", 0)

            if percent > 90:

                analysis.append(
                    f"磁盘占用过高: {percent}%"
                )

        if tool == "get_top_processes":

            processes = result.get("result", [])

            if processes:

                top = processes[0]

                analysis.append(
                    f"高CPU进程: "
                    f"{top.get('name')} "
                    f"CPU={top.get('cpu_percent')}%"
                )

    if not analysis:

        analysis.append("系统运行正常")

    return analysis