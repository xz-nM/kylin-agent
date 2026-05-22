import subprocess
import os
import re

LOG_WHITELIST = [
    "/var/log/syslog",
    "/var/log/messages",
    "/var/log/kern.log",
    "/var/log/auth.log",
    "/var/log/nginx/",
    "/var/log/mysql/",
    "/var/log/postgresql/",
    "/tmp/"
]


def is_path_allowed(path: str) -> bool:
    """检查日志路径是否在白名单中"""
    abs_path = os.path.abspath(path)
    for allowed in LOG_WHITELIST:
        if abs_path.startswith(os.path.abspath(allowed)):
            return True
    return False


def query_journalctl(units: str = None, priority: str = None, since: str = None, lines: int = 50):
    """查询 journalctl 日志"""
    try:
        cmd = ["journalctl", "--no-pager", "-n", str(lines)]
        if units:
            cmd += ["-u", units]
        if priority:
            cmd += ["-p", priority]
        if since:
            cmd += ["--since", since]

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        output = result.stdout or result.stderr
        return {
            "lines": len(output.strip().split("\n")),
            "content": output[:3000]
        }
    except Exception as e:
        return {"error": str(e)}


def search_log(keyword: str, log_path: str = None, lines: int = 100):
    """在日志文件中搜索关键词"""
    try:
        if log_path:
            if not is_path_allowed(log_path):
                return {"error": f"日志路径不在白名单中: {log_path}"}
            if not os.path.exists(log_path):
                return {"error": f"日志文件不存在: {log_path}"}

            grep_cmd = ["grep", "-i", keyword, log_path]
            result = subprocess.run(grep_cmd, capture_output=True, text=True, timeout=30)
            matches = result.stdout.strip().split("\n") if result.stdout.strip() else []
            return {
                "keyword": keyword,
                "log_path": log_path,
                "match_count": len(matches),
                "matches": matches[:lines]
            }
        else:
            # 使用 journalctl 搜索
            result = subprocess.run(
                ["journalctl", "--no-pager", "-n", str(lines), "--grep", keyword],
                capture_output=True, text=True, timeout=15
            )
            output = result.stdout or result.stderr
            return {
                "keyword": keyword,
                "source": "journalctl",
                "lines": len(output.strip().split("\n")) if output.strip() else 0,
                "content": output[:3000]
            }
    except Exception as e:
        return {"error": str(e)}


def tail_log(log_path: str, lines: int = 50):
    """实时查看日志尾部内容"""
    try:
        if not is_path_allowed(log_path):
            return {"error": f"日志路径不在白名单中: {log_path}"}
        if not os.path.exists(log_path):
            return {"error": f"日志文件不存在: {log_path}"}

        result = subprocess.run(
            ["tail", "-n", str(lines), log_path],
            capture_output=True, text=True, timeout=10
        )
        return {
            "log_path": log_path,
            "lines": lines,
            "content": result.stdout
        }
    except Exception as e:
        return {"error": str(e)}


def filter_log_by_time(log_path: str, start_time: str, end_time: str = None):
    """按时间范围过滤日志"""
    try:
        if not is_path_allowed(log_path):
            return {"error": f"日志路径不在白名单中: {log_path}"}

        if end_time:
            cmd = ["awk", f'$0 >= "{start_time}" && $0 <= "{end_time}"', log_path]
        else:
            cmd = ["awk", f'$0 >= "{start_time}"', log_path]

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        return {
            "log_path": log_path,
            "start_time": start_time,
            "end_time": end_time or "now",
            "match_count": len(result.stdout.strip().split("\n")) if result.stdout.strip() else 0,
            "content": result.stdout[:3000]
        }
    except Exception as e:
        return {"error": str(e)}
