import os
import shutil
import stat

# 安全白名单目录
SAFE_CLEAN_DIRS = [
    "/tmp/",
    "/var/tmp/",
    "/var/log/",
]

# 禁止删除的系统关键路径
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
]


def is_protected_path(path: str) -> bool:
    """检查是否为受保护的系统路径"""
    abs_path = os.path.abspath(path)
    for protected in PROTECTED_PATHS:
        if abs_path == os.path.abspath(protected) or abs_path.startswith(os.path.abspath(protected) + os.sep):
            return True
    return False


def is_safe_clean_path(path: str) -> bool:
    """检查是否在安全清理目录中"""
    abs_path = os.path.abspath(path)
    for safe in SAFE_CLEAN_DIRS:
        if abs_path.startswith(os.path.abspath(safe)):
            return True
    return False


def list_files(path: str, max_depth: int = 1):
    """列出目录内容（安全版本）"""
    try:
        if not os.path.exists(path):
            return {"error": f"路径不存在: {path}"}

        items = []
        for entry in os.listdir(path):
            full_path = os.path.join(path, entry)
            try:
                stat_info = os.stat(full_path)
                items.append({
                    "name": entry,
                    "path": full_path,
                    "type": "dir" if os.path.isdir(full_path) else "file",
                    "size": stat_info.st_size,
                    "modified": str(stat_info.st_mtime)
                })
            except Exception:
                items.append({
                    "name": entry,
                    "path": full_path,
                    "type": "unknown"
                })

        return {
            "path": path,
            "total": len(items),
            "items": sorted(items, key=lambda x: (x["type"], x["name"]))
        }
    except PermissionError:
        return {"error": f"权限不足，无法访问: {path}"}
    except Exception as e:
        return {"error": str(e)}


def get_disk_usage():
    """获取磁盘使用情况"""
    try:
        import psutil
        disk = psutil.disk_usage(os.path.abspath(os.sep))
        partitions = []
        for part in psutil.disk_partitions():
            try:
                usage = psutil.disk_usage(part.mountpoint)
                partitions.append({
                    "device": part.device,
                    "mountpoint": part.mountpoint,
                    "fstype": part.fstype,
                    "total": usage.total,
                    "used": usage.used,
                    "free": usage.free,
                    "percent": usage.percent
                })
            except Exception:
                continue

        return {
            "root": {
                "total": disk.total,
                "used": disk.used,
                "free": disk.free,
                "percent": disk.percent
            },
            "partitions": partitions
        }
    except Exception as e:
        return {"error": str(e)}


def clean_temp_files(path: str = "/tmp/", days: int = 7):
    """清理临时文件（安全版本）"""
    try:
        if not is_safe_clean_path(path):
            return {"error": f"路径不在安全清理白名单中: {path}"}

        if not os.path.exists(path):
            return {"error": f"路径不存在: {path}"}

        import time
        now = time.time()
        cutoff = now - (days * 86400)
        cleaned = 0
        freed_space = 0
        errors = []

        for entry in os.listdir(path):
            full_path = os.path.join(path, entry)
            try:
                if os.path.isfile(full_path) or os.path.islink(full_path):
                    stat_info = os.stat(full_path)
                    if stat_info.st_mtime < cutoff:
                        freed_space += stat_info.st_size
                        os.remove(full_path)
                        cleaned += 1
            except Exception as e:
                errors.append(str(e))
                continue

        return {
            "path": path,
            "cleaned_count": cleaned,
            "freed_bytes": freed_space,
            "days_threshold": days,
            "errors": errors[:5] if errors else None
        }
    except Exception as e:
        return {"error": str(e)}


def read_file_content(path: str, max_size: int = 1048576):
    """安全地读取文件内容（限制大小）"""
    try:
        if is_protected_path(path):
            return {"error": f"禁止读取受保护的系统路径: {path}"}

        if not os.path.exists(path):
            return {"error": f"文件不存在: {path}"}

        if os.path.getsize(path) > max_size:
            return {"error": f"文件过大，无法读取 (>{max_size/1024/1024}MB)"}

        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()

        return {
            "path": path,
            "size": len(content),
            "content": content[:5000]
        }
    except Exception as e:
        return {"error": str(e)}
