"""
日志分析工具 — journalctl + 文件日志 + Python 原生 fallback
支持麒麟操作系统 / 通用 Linux
"""
import subprocess
import os
import re
import fnmatch

# 日志读取白名单
LOG_READ_WHITELIST = [
    "/var/log/",
    "/tmp/",
    "/var/tmp/",
    "/run/",
]

# 额外允许的具体文件
ALLOWED_LOG_FILES = [
    "/etc/hostname",
    "/etc/os-release",
    "/etc/kylin-release",
    "/etc/hosts",
    "/etc/resolv.conf",
    "/proc/version",
    "/proc/cpuinfo",
    "/proc/meminfo",
]


def _is_path_allowed(path: str) -> bool:
    """检查路径是否在允许读取白名单中"""
    abs_path = os.path.abspath(os.path.realpath(path))
    # 跳过 /proc /sys 中的敏感内容
    if abs_path.startswith("/proc/") and not abs_path.endswith(("version", "cpuinfo", "meminfo", "loadavg")):
        return False
    if abs_path.startswith("/sys/"):
        return False
    for safe in LOG_READ_WHITELIST:
        if abs_path.startswith(os.path.abspath(safe)):
            return True
    for allowed in ALLOWED_LOG_FILES:
        if abs_path == os.path.abspath(allowed):
            return True
    return False


def _has_command(cmd: str) -> bool:
    """检测命令是否存在"""
    try:
        r = subprocess.run(["which", cmd], capture_output=True, text=True, timeout=2)
        return r.returncode == 0 and bool(r.stdout.strip())
    except Exception:
        return False


def query_journalctl(unit: str = None, priority: str = None, since: str = None, lines: int = 50):
    """查询 journalctl 系统日志"""
    if not _has_command("journalctl"):
        return {
            "error": "journalctl 命令不可用，请确认运行在麒麟/Linux 系统上。"
                     "可尝试使用 search_log 查询日志文件。",
            "fallback_hint": "search_log",
        }

    try:
        cmd = ["journalctl", "--no-pager", "-n", str(min(lines, 200))]
        if unit:
            cmd += ["-u", str(unit)]
        if priority:
            cmd += ["-p", str(priority)]
        if since:
            cmd += ["--since", str(since)]

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        output = (result.stdout or result.stderr or "").strip()
        content_lines = output.split("\n") if output else []

        return {
            "query": {
                "unit": unit,
                "priority": priority,
                "since": since,
                "lines_limit": lines,
            },
            "total_lines": len(content_lines),
            "content": "\n".join(content_lines[:min(lines, 200)]),
        }
    except subprocess.TimeoutExpired:
        return {"error": "journalctl 查询超时，请缩小时间范围或减少行数"}
    except PermissionError:
        return {"error": "权限不足，请在麒麟系统上使用 sudo 运行. 示例: sudo journalctl --no-pager -n 50"}
    except FileNotFoundError:
        return {"error": "journalctl 命令不存在"}
    except Exception as e:
        return {"error": str(e)}


def search_log(keyword: str, log_path: str = None, lines: int = 100):
    """搜索日志关键词 — 优先 Python 原生实现，免去 grep 依赖"""
    if not keyword:
        return {"error": "请指定搜索关键词"}

    # 方式1：指定了日志文件路径
    if log_path:
        if not _is_path_allowed(log_path):
            return {"error": f"日志路径不在白名单中: {log_path}。允许的路径: {', '.join(LOG_READ_WHITELIST)}"}
        if not os.path.exists(log_path):
            return {"error": f"文件不存在: {log_path}"}
        return _search_in_file(keyword, log_path, lines)

    # 方式2：从 journalctl 搜索
    if _has_command("journalctl"):
        try:
            result = subprocess.run(
                ["journalctl", "--no-pager", "-n", str(min(lines, 200)), "--grep", keyword],
                capture_output=True, text=True, timeout=15
            )
            output = (result.stdout or "").strip()
            matches = output.split("\n") if output else []
            return {
                "keyword": keyword,
                "source": "journalctl",
                "match_count": len(matches),
                "content": "\n".join(matches[:lines]),
            }
        except Exception as e:
            return {"error": f"journalctl 搜索失败: {e}"}

    # 方式3：扫描 /var/log 下常见日志文件
    return _scan_log_files(keyword, lines)


def _search_in_file(keyword: str, filepath: str, max_lines: int) -> dict:
    """Python 原生实现 grep，不需要系统 grep 命令"""
    matches = []
    try:
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            for line_num, line in enumerate(f, 1):
                if keyword.lower() in line.lower():
                    matches.append(f"L{line_num}: {line.rstrip()}")
                    if len(matches) >= max_lines:
                        break
        return {
            "keyword": keyword,
            "log_path": filepath,
            "match_count": len(matches),
            "matches": matches,
        }
    except PermissionError:
        return {"error": f"权限不足，无法读取: {filepath}。请使用 sudo 运行"}
    except Exception as e:
        return {"error": str(e)}


def _scan_log_files(keyword: str, max_lines: int) -> dict:
    """自动扫描 /var/log 中的日志文件"""
    results = {}
    scan_dirs = ["/var/log/", "/tmp/"]
    total_matches = 0

    for scan_dir in scan_dirs:
        if not os.path.isdir(scan_dir):
            continue
        try:
            for entry in sorted(os.listdir(scan_dir)):
                fpath = os.path.join(scan_dir, entry)
                if not os.path.isfile(fpath):
                    continue
                # 跳过二进制/非文本文件
                ext = os.path.splitext(entry)[1]
                if ext in (".gz", ".bz2", ".xz", ".zip", ".journal", ".dat", ".bin"):
                    continue
                try:
                    size = os.path.getsize(fpath)
                    if size > 50 * 1024 * 1024:  # 跳过 >50MB
                        continue
                    if size == 0:
                        continue
                    with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                        matched_lines = []
                        for line_num, line in enumerate(f, 1):
                            if keyword.lower() in line.lower():
                                matched_lines.append(f"L{line_num}: {line.rstrip()}")
                                total_matches += 1
                                if len(matched_lines) >= 20:
                                    break
                        if matched_lines:
                            results[entry] = {
                                "match_count": len(matched_lines),
                                "sample": matched_lines[:5],
                            }
                except Exception:
                    continue
        except PermissionError:
            continue

    return {
        "keyword": keyword,
        "source": "log_file_scan",
        "scanned_dirs": scan_dirs,
        "total_matches": total_matches,
        "files_with_matches": len(results),
        "details": results,
    }


def tail_log(log_path: str, lines: int = 50):
    """读取日志文件尾部内容 — Python 原生实现，无需 tail 命令"""
    if not _is_path_allowed(log_path):
        return {"error": f"日志路径不在白名单中: {log_path}。允许的路径: {', '.join(LOG_READ_WHITELIST)}"}
    if not os.path.exists(log_path):
        return {"error": f"文件不存在: {log_path}"}

    try:
        file_size = os.path.getsize(log_path)
        if file_size == 0:
            return {"log_path": log_path, "lines": 0, "content": "(文件为空)", "file_size": 0}

        # 读取最后 N 行
        with open(log_path, "r", encoding="utf-8", errors="ignore") as f:
            if file_size < 1024 * 1024:  # <1MB 直接读
                all_lines = f.readlines()
                content = "".join(all_lines[-lines:])
            else:
                # 大文件从尾部读取
                f.seek(max(0, file_size - 65536))
                chunk = f.read()
                all_lines = chunk.split("\n")
                content = "\n".join(all_lines[-lines:])

        return {
            "log_path": log_path,
            "lines_shown": min(lines, len(all_lines)),
            "file_size": file_size,
            "content": content,
        }
    except PermissionError:
        return {"error": f"权限不足，无法读取: {log_path}。建议使用 sudo"}
    except Exception as e:
        return {"error": str(e)}


def filter_log_by_time(log_path: str, start_time: str, end_time: str = None, lines: int = 100):
    """按时间范围过滤日志 — Python 原生实现"""
    if not _is_path_allowed(log_path):
        return {"error": f"日志路径不在白名单中: {log_path}。允许的路径: {', '.join(LOG_READ_WHITELIST)}"}
    if not os.path.exists(log_path):
        return {"error": f"文件不存在: {log_path}"}

    try:
        matched = []
        with open(log_path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                line_stripped = line.rstrip()
                if not line_stripped:
                    continue
                # 检查该行是否包含时间戳
                if start_time in line_stripped:
                    matched.append(line_stripped)
                elif end_time and end_time in line_stripped:
                    matched.append(line_stripped)
                elif matched and len(matched) < lines:
                    matched.append(line_stripped)
                if len(matched) >= lines:
                    break

        return {
            "log_path": log_path,
            "start_time": start_time,
            "end_time": end_time or "(无限制)",
            "match_count": len(matched),
            "content": "\n".join(matched),
        }
    except PermissionError:
        return {"error": f"权限不足，无法读取: {log_path}。建议使用 sudo"}
    except Exception as e:
        return {"error": str(e)}
