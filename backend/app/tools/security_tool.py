import os
import subprocess


def check_file_permissions(path: str):
    """检查文件或目录的权限"""
    try:
        if not os.path.exists(path):
            return {"error": f"路径不存在: {path}"}

        stat_info = os.stat(path)
        mode = stat_info.st_mode
        perms = oct(mode & 0o777)

        return {
            "path": path,
            "permissions": perms,
            "owner": stat_info.st_uid,
            "group": stat_info.st_gid,
            "is_suid": bool(mode & 0o4000),
            "is_sgid": bool(mode & 0o2000),
            "is_sticky": bool(mode & 0o1000),
            "type": "dir" if os.path.isdir(path) else "file"
        }
    except Exception as e:
        return {"error": str(e)}


def check_world_writable():
    """检查系统中全局可写的危险文件"""
    try:
        result = subprocess.run(
            ["find", "/etc", "-type", "f", "-perm", "-o+w"],
            capture_output=True, text=True, timeout=30
        )
        world_writable = result.stdout.strip().split("\n") if result.stdout.strip() else []

        return {
            "world_writable_count": len(world_writable),
            "world_writable_files": world_writable[:20]
        }
    except Exception as e:
        return {"error": str(e)}


def check_suid_files():
    """检查 SUID 文件"""
    try:
        result = subprocess.run(
            ["find", "/usr", "-type", "f", "-perm", "-4000"],
            capture_output=True, text=True, timeout=30
        )
        suid_files = result.stdout.strip().split("\n") if result.stdout.strip() else []

        return {
            "suid_count": len(suid_files),
            "suid_files": suid_files[:20]
        }
    except Exception as e:
        return {"error": str(e)}


def get_selinux_status():
    """获取 SELinux 或 AppArmor 状态"""
    try:
        # 检查 SELinux
        result = subprocess.run(
            ["getenforce"],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0:
            return {"selinux": result.stdout.strip()}

        # 检查 AppArmor
        result = subprocess.run(
            ["aa-status"],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0:
            return {"apparmor": "enabled"}

        return {"status": "disabled"}
    except Exception:
        return {"status": "disabled"}
