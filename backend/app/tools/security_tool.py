"""
安全检查工具 — 文件权限扫描 / SUID检查 / SELinux状态
支持麒麟操作系统 / 通用 Linux
"""
import os
import stat
import subprocess

SCAN_PATHS = {
    "world_writable": ["/etc", "/usr/local/etc", "/opt"],
    "suid": ["/usr/bin", "/usr/sbin", "/bin", "/sbin", "/usr/local/bin"],
}


def _has_command(cmd: str) -> bool:
    """检测命令是否存在"""
    try:
        r = subprocess.run(["which", cmd], capture_output=True, text=True, timeout=2)
        return r.returncode == 0 and bool(r.stdout.strip())
    except Exception:
        return False


def _safe_walk(root: str, max_depth: int = 3, max_files: int = 5000):
    """安全的目录遍历（限制深度和数量）"""
    entries = []
    root_depth = root.rstrip(os.sep).count(os.sep)
    count = 0

    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        depth = dirpath.rstrip(os.sep).count(os.sep) - root_depth
        if depth > max_depth:
            dirnames.clear()
            continue
        for fname in filenames:
            entries.append(os.path.join(dirpath, fname))
            count += 1
            if count >= max_files:
                return entries
    return entries


def check_file_permissions(path: str):
    """检查指定文件或目录的权限详情"""
    try:
        if not os.path.exists(path):
            return {"error": f"路径不存在: {path}"}

        st = os.stat(path)
        mode = st.st_mode
        perms = oct(mode & 0o777)
        mode_full = oct(mode)

        # 解释权限
        perms_readable = (
            ("d" if os.path.isdir(path) else ("l" if os.path.islink(path) else "-")) +
            ("r" if mode & 0o400 else "-") +
            ("w" if mode & 0o200 else "-") +
            ("x" if mode & 0o100 else "-") +
            ("r" if mode & 0o40 else "-") +
            ("w" if mode & 0o20 else "-") +
            ("x" if mode & 0o10 else "-") +
            ("r" if mode & 0o4 else "-") +
            ("w" if mode & 0o2 else "-") +
            ("x" if mode & 0o1 else "-")
        )

        risk_flags = []
        if os.path.isfile(path) and (mode & 0o002):
            risk_flags.append("world_writable")
        if mode & 0o4000:
            risk_flags.append("suid")
        if mode & 0o2000:
            risk_flags.append("sgid")
        if mode & 0o777 == 0o777:
            risk_flags.append("full_permission")

        return {
            "path": path,
            "permissions_raw": perms_readable,
            "permissions_octal": perms,
            "mode_full": mode_full,
            "owner_uid": st.st_uid,
            "owner_name": _uid_to_name(st.st_uid),
            "group_gid": st.st_gid,
            "group_name": _gid_to_name(st.st_gid),
            "size": st.st_size,
            "modified": str(st.st_mtime),
            "is_suid": bool(mode & 0o4000),
            "is_sgid": bool(mode & 0o2000),
            "is_sticky": bool(mode & 0o1000),
            "is_world_writable": bool(mode & 0o002),
            "risk_flags": risk_flags,
            "risk_warning": "文件存在安全风险: " + ", ".join(risk_flags) if risk_flags else "安全",
        }
    except PermissionError:
        return {"error": f"权限不足，无法访问: {path}"}
    except Exception as e:
        return {"error": str(e)}


def _uid_to_name(uid: int) -> str:
    """将 UID 转为用户名"""
    try:
        import pwd
        return pwd.getpwuid(uid).pw_name
    except (ImportError, KeyError):
        return str(uid)


def _gid_to_name(gid: int) -> str:
    """将 GID 转为组名"""
    try:
        import grp
        return grp.getgrgid(gid).gr_name
    except (ImportError, KeyError):
        return str(gid)


def check_world_writable():
    """扫描系统中全局可写的危险文件 — Python 原生实现，无需 find 命令"""
    found = []
    scanned = 0
    errors = []

    for scan_root in SCAN_PATHS["world_writable"]:
        if not os.path.isdir(scan_root):
            continue
        try:
            for entry in _safe_walk(scan_root, max_depth=4, max_files=3000):
                scanned += 1
                try:
                    mode = os.stat(entry).st_mode
                    # 检查 other-writable (--x--x--x 的最低写位)
                    if mode & 0o002:
                        found.append({
                            "path": entry,
                            "permissions": oct(mode & 0o777),
                            "owner": _uid_to_name(os.stat(entry).st_uid),
                        })
                except (OSError, PermissionError):
                    continue
        except PermissionError:
            errors.append(f"Permission denied: {scan_root}")
        except Exception as e:
            errors.append(f"{scan_root}: {e}")

    return {
        "world_writable_count": len(found),
        "world_writable_files": found[:20],
        "scanned_directories": SCAN_PATHS["world_writable"],
        "total_scanned": scanned,
        "errors": errors[:5] if errors else None,
        "warning": f"发现 {len(found)} 个全局可写文件，存在安全风险" if found else "未发现全局可写文件，安全",
    }


def check_suid_files():
    """扫描 SUID 文件 — Python 原生实现"""
    found = []
    scanned = 0
    errors = []

    for scan_root in SCAN_PATHS["suid"]:
        if not os.path.isdir(scan_root):
            continue
        try:
            for entry in _safe_walk(scan_root, max_depth=4, max_files=5000):
                scanned += 1
                try:
                    mode = os.stat(entry).st_mode
                    if os.path.isfile(entry) and (mode & stat.S_ISUID):
                        found.append({
                            "path": entry,
                            "owner": _uid_to_name(os.stat(entry).st_uid),
                            "permissions": oct(mode & 0o777),
                        })
                except (OSError, PermissionError):
                    continue
        except PermissionError:
            errors.append(f"Permission denied: {scan_root}")
        except Exception as e:
            errors.append(f"{scan_root}: {e}")

    return {
        "suid_count": len(found),
        "suid_files": found[:30],
        "scanned_directories": SCAN_PATHS["suid"],
        "total_scanned": scanned,
        "errors": errors[:5] if errors else None,
        "warning": ("发现 SUID 文件，请逐项审核来源" if found else "SUID 文件扫描正常"),
    }


def get_selinux_status():
    """获取 SELinux / AppArmor / kylin MAC 状态"""
    status = {}
    methods_tried = []

    # 1. SELinux
    if _has_command("getenforce"):
        try:
            r = subprocess.run(["getenforce"], capture_output=True, text=True, timeout=5)
            status["selinux"] = r.stdout.strip() if r.returncode == 0 else "error"
            methods_tried.append("selinux")
        except Exception:
            status["selinux"] = "check_failed"

    # 2. AppArmor
    if _has_command("aa-status"):
        try:
            r = subprocess.run(["aa-status"], capture_output=True, text=True, timeout=5)
            status["apparmor"] = "enabled" if r.returncode == 0 else "disabled"
            methods_tried.append("apparmor")
        except Exception:
            status["apparmor"] = "check_failed"

    # 3. 麒麟安全框架 (KYLIN MAC)
    kylin_sec_paths = [
        "/etc/kylin-security/",
        "/etc/security/kylin/",
        "/usr/lib/kylin-security/",
    ]
    for p in kylin_sec_paths:
        if os.path.exists(p):
            status["kylin_mac"] = "detected"
            methods_tried.append("kylin_mac")
            break

    # 4. 检查 /sys/kernel/security (LSM)
    if os.path.isdir("/sys/kernel/security"):
        try:
            lsm_path = "/sys/kernel/security/lsm"
            if os.path.exists(lsm_path):
                with open(lsm_path, "r") as f:
                    status["lsm"] = f.read().strip()
        except Exception:
            pass

    status["methods_checked"] = methods_tried
    status["note"] = ("麒麟操作系统建议启用 SELinux 或 kylin MAC 安全框架"
                      if not methods_tried else "安全框架正在运行")

    return status
