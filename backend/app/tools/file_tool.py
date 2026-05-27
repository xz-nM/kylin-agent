"""
文件管理工具 — 安全文件操作（白名单保护模式）
支持麒麟操作系统 / 通用 Linux
"""
import os
import time
import shutil

# 允许清理的目录白名单
SAFE_CLEAN_DIRS = [
    "/tmp/",
    "/var/tmp/",
    "/var/cache/",
    "/var/log/journal/",
    "/home/",
]

# 禁止操作的系统关键路径（任何写操作都拒绝）
PROTECTED_PATHS = [
    "/etc",
    "/boot",
    "/usr",
    "/bin",
    "/sbin",
    "/lib",
    "/lib64",
    "/proc",
    "/sys",
    "/dev",
    "/root",
    "/var/lib",
    "/var/run",
    "/run",
]


def _is_protected_path(path: str) -> bool:
    """检查是否为受保护的系统路径"""
    abs_path = os.path.abspath(os.path.realpath(path))
    for protected in PROTECTED_PATHS:
        protected_abs = os.path.abspath(protected)
        if abs_path == protected_abs or abs_path.startswith(protected_abs + os.sep):
            return True
    return False


def _is_safe_clean_path(path: str) -> bool:
    """检查是否在安全清理目录中"""
    abs_path = os.path.abspath(os.path.realpath(path))
    for safe in SAFE_CLEAN_DIRS:
        if abs_path.startswith(os.path.abspath(safe)):
            return True
    return False


def list_files(path: str = "/tmp", max_depth: int = 1):
    """列出目录内容（安全版本）"""
    if not path:
        path = "/tmp"
    if _is_protected_path(path) and max_depth <= 1:
        return {"error": f"受保护的系统路径，禁止浏览: {path}"}

    if not os.path.exists(path):
        return {"error": f"路径不存在: {path}"}

    try:
        items = []
        for entry in sorted(os.listdir(path)):
            full_path = os.path.join(path, entry)
            item = {"name": entry, "path": full_path}
            try:
                st = os.lstat(full_path)
                if os.path.isdir(full_path):
                    item["type"] = "dir"
                elif os.path.islink(full_path):
                    item["type"] = "symlink"
                else:
                    item["type"] = "file"
                item["size"] = st.st_size
                item["modified"] = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(st.st_mtime))
            except Exception:
                item["type"] = "unknown"

            items.append(item)

        return {
            "path": path,
            "total": len(items),
            "dirs": sum(1 for i in items if i.get("type") == "dir"),
            "files": sum(1 for i in items if i.get("type") == "file"),
            "items": items[:50],
            "truncated": len(items) > 50,
        }
    except PermissionError:
        return {"error": f"权限不足，无法访问: {path}。请使用 sudo 运行"}
    except Exception as e:
        return {"error": str(e)}


def get_disk_usage():
    """获取磁盘使用情况"""
    try:
        import psutil
        partitions_info = []
        for part in psutil.disk_partitions():
            try:
                usage = psutil.disk_usage(part.mountpoint)
                partitions_info.append({
                    "device": part.device,
                    "mountpoint": part.mountpoint,
                    "fstype": part.fstype,
                    "total_gb": round(usage.total / (1024**3), 2),
                    "used_gb": round(usage.used / (1024**3), 2),
                    "free_gb": round(usage.free / (1024**3), 2),
                    "percent": usage.percent,
                })
            except (PermissionError, OSError):
                continue

        root_usage = psutil.disk_usage(os.path.abspath(os.sep))
        return {
            "root": {
                "total_gb": round(root_usage.total / (1024**3), 2),
                "used_gb": round(root_usage.used / (1024**3), 2),
                "free_gb": round(root_usage.free / (1024**3), 2),
                "percent": root_usage.percent,
            },
            "partitions": partitions_info,
            "warning": "磁盘使用率 > 90%，建议清理" if root_usage.percent > 90 else None,
        }
    except ImportError:
        return {"error": "psutil 未安装，无法获取磁盘信息。运行: pip install psutil"}
    except Exception as e:
        return {"error": str(e)}


def clean_temp_files(path: str = "/tmp/", days: int = 7, max_files: int = 1000):
    """清理临时文件（安全白名单模式）"""
    if _is_protected_path(path):
        return {
            "status": "blocked",
            "error": f"受保护的系统路径，禁止清理: {path}。\n允许的路径: {', '.join(SAFE_CLEAN_DIRS)}",
        }

    if not _is_safe_clean_path(path):
        return {
            "status": "blocked",
            "error": f"路径不在安全清理白名单中。\n允许的路径: {', '.join(SAFE_CLEAN_DIRS)}",
        }

    if not os.path.exists(path):
        return {"error": f"路径不存在: {path}"}
    if not os.path.isdir(path):
        return {"error": f"路径不是目录: {path}"}

    try:
        now = time.time()
        cutoff = now - (days * 86400)
        cleaned = 0
        freed_bytes = 0
        errors = []
        skipped = 0

        entries = os.listdir(path)
        for entry in entries[:max_files]:
            full_path = os.path.join(path, entry)
            try:
                if os.path.isfile(full_path) and not os.path.islink(full_path):
                    st = os.lstat(full_path)
                    if st.st_mtime < cutoff:
                        size = st.st_size
                        os.remove(full_path)
                        cleaned += 1
                        freed_bytes += size
                    else:
                        skipped += 1
            except PermissionError:
                errors.append(f"Permission denied: {entry}")
            except Exception as e:
                errors.append(f"{entry}: {str(e)}")
                continue

        return {
            "path": path,
            "cleaned_count": cleaned,
            "skipped_count": skipped,
            "freed_bytes": freed_bytes,
            "freed_mb": round(freed_bytes / (1024**2), 2),
            "days_threshold": days,
            "total_checked": len(entries[:max_files]),
            "errors": errors[:10] if errors else None,
        }
    except PermissionError:
        return {"error": f"权限不足，无法清理: {path}。请使用 sudo 运行"}
    except Exception as e:
        return {"error": str(e)}


def read_file_content(path: str, max_size: int = 1048576):
    """安全地读取文件内容（限制大小 + 保护路径 + 权限检查）"""
    if _is_protected_path(path):
        return {
            "status": "blocked",
            "error": f"受保护的系统路径，禁止读取: {path}",
        }

    if not os.path.exists(path):
        return {"error": f"文件不存在: {path}"}

    if os.path.isdir(path):
        return {"error": f"目标是一个目录，请使用 list_files: {path}"}

    try:
        actual_size = os.path.getsize(path)
        if actual_size > max_size:
            return {
                "error": f"文件过大 ({actual_size / 1024 / 1024:.1f}MB)，最大允许 {max_size / 1024 / 1024:.0f}MB",
                "file_size": actual_size,
                "suggestion": "请使用 tail_log 只读取文件末尾，或使用 search_log 进行关键词搜索",
            }

        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()

        return {
            "path": path,
            "file_size": actual_size,
            "chars_read": len(content),
            "content": content[:5000],
            "truncated": len(content) > 5000,
        }
    except PermissionError:
        return {"error": f"权限不足，无法读取: {path}。请使用 sudo 运行"}
    except UnicodeDecodeError:
        return {"error": f"文件是二进制格式，无法以文本方式读取: {path}"}
    except Exception as e:
        return {"error": str(e)}
