"""
服务管理工具 — systemd 服务管控 + 进程监控
支持麒麟操作系统 / 通用 Linux
"""
import subprocess
import re
import os
import psutil


def _has_systemctl() -> bool:
    """检测 systemctl 是否可用"""
    try:
        r = subprocess.run(["which", "systemctl"], capture_output=True, text=True, timeout=3)
        return r.returncode == 0 and bool(r.stdout.strip())
    except Exception:
        return False


def _run_systemctl(args: list, timeout: int = 15) -> dict:
    """安全地执行 systemctl 命令"""
    try:
        result = subprocess.run(
            ["systemctl"] + args,
            capture_output=True, text=True, timeout=timeout
        )
        stdout = result.stdout.strip()
        stderr = result.stderr.strip()
        return {
            "success": result.returncode == 0,
            "stdout": stdout,
            "stderr": stderr,
            "returncode": result.returncode,
        }
    except FileNotFoundError:
        return {"success": False, "error": "systemctl 命令不存在，请确认当前运行在麒麟/Linux 系统中"}
    except subprocess.TimeoutExpired:
        return {"success": False, "error": f"systemctl 命令执行超时 (>{timeout}s)"}
    except PermissionError:
        return {"success": False, "error": "权限不足，请使用 sudo 或以 root 身份运行"}
    except Exception as e:
        return {"success": False, "error": str(e)}


def get_service_status(service_name: str = None):
    """获取 systemd 服务状态"""
    if not _has_systemctl():
        return {"error": "systemctl 不可用，无法查询服务状态。请确认运行在麒麟/Linux 系统上", "platform": os.name}

    try:
        if service_name:
            args = ["status", service_name]
            r = _run_systemctl(args)
            output = r["stdout"] + "\n" + r["stderr"]
            active_match = re.search(r"Active:\s*(\S+)", output)
            loaded_match = re.search(r"Loaded:\s*(\S+)", output)
            return {
                "service": service_name,
                "loaded": loaded_match.group(1) if loaded_match else "unknown",
                "active": active_match.group(1) if active_match else "unknown",
                "details": output[:800],
                "success": r["success"],
            }
        else:
            # 列出所有服务
            r = _run_systemctl(["list-units", "--type=service", "--all", "--no-pager", "--no-legend"], timeout=12)
            services = []
            for line in r["stdout"].split("\n"):
                line = line.strip()
                if not line:
                    continue
                parts = line.split()
                if len(parts) >= 3:
                    services.append({
                        "name": parts[0],
                        "load": parts[1],
                        "active": parts[2],
                        "sub": parts[3] if len(parts) >= 4 else "",
                    })
            return {
                "services": services[:80],
                "total": len(services),
                "note": "如需查看特定服务详情，请指定 service_name 参数",
            }
    except Exception as e:
        return {"error": str(e)}


def start_service(service_name: str):
    """启动 systemd 服务"""
    if not _has_systemctl():
        return {"error": "systemctl 不可用"}
    if not service_name:
        return {"error": "请指定要启动的服务名称"}

    # 安全检查：拒绝操作核心服务
    DANGEROUS_TARGETS = ["systemd", "kernel", "kylin-security", "dbus", "polkit"]
    for t in DANGEROUS_TARGETS:
        if t in service_name.lower():
            return {
                "status": "blocked",
                "service": service_name,
                "reason": f"出于安全考虑，禁止操作系统核心服务: {t}",
            }

    r = _run_systemctl(["start", service_name], timeout=30)
    return {
        "service": service_name,
        "action": "start",
        "success": r["success"],
        "message": r["stderr"] or r.get("error") or ("启动成功" if r["success"] else "启动失败"),
        "stdout": r["stdout"],
    }


def stop_service(service_name: str):
    """停止 systemd 服务"""
    if not _has_systemctl():
        return {"error": "systemctl 不可用"}
    if not service_name:
        return {"error": "请指定要停止的服务名称"}

    DANGEROUS_TARGETS = ["systemd", "kernel", "kylin-security", "dbus", "polkit"]
    for t in DANGEROUS_TARGETS:
        if t in service_name.lower():
            return {
                "status": "blocked",
                "service": service_name,
                "reason": f"出于安全考虑，禁止操作系统核心服务: {t}",
            }

    r = _run_systemctl(["stop", service_name], timeout=30)
    return {
        "service": service_name,
        "action": "stop",
        "success": r["success"],
        "message": r["stderr"] or r.get("error") or ("停止成功" if r["success"] else "停止失败"),
    }


def restart_service(service_name: str):
    """重启 systemd 服务"""
    if not _has_systemctl():
        return {"error": "systemctl 不可用"}
    if not service_name:
        return {"error": "请指定要重启的服务名称"}

    DANGEROUS_TARGETS = ["systemd", "kernel", "kylin-security", "dbus", "polkit"]
    for t in DANGEROUS_TARGETS:
        if t in service_name.lower():
            return {
                "status": "blocked",
                "service": service_name,
                "reason": f"出于安全考虑，禁止操作系统核心服务: {t}",
            }

    r = _run_systemctl(["restart", service_name], timeout=30)
    return {
        "service": service_name,
        "action": "restart",
        "success": r["success"],
        "message": r["stderr"] or r.get("error") or ("重启成功" if r["success"] else "重启失败"),
    }


def get_zombie_processes():
    """检测僵尸进程 — 优先用 psutil，fallback 到 ps 命令"""
    zombies = []
    method = "psutil"

    # 方式1：psutil（跨平台，不需要额外命令）
    try:
        for proc in psutil.process_iter(['pid', 'name', 'status']):
            try:
                if proc.info['status'] == psutil.STATUS_ZOMBIE:
                    zombies.append({
                        "pid": proc.info['pid'],
                        "name": proc.info['name'] or "unknown",
                        "state": "Z",
                    })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
    except Exception:
        zombies = []
        method = "ps_fallback"

    # 方式2：ps 命令 fallback
    if not zombies:
        try:
            result = subprocess.run(
                ["ps", "-eo", "pid,stat,comm"],
                capture_output=True, text=True, timeout=10
            )
            for line in result.stdout.strip().split("\n")[1:]:
                parts = line.split(None, 2)
                if len(parts) >= 2 and "Z" in parts[1]:
                    zombies.append({
                        "pid": parts[0],
                        "state": parts[1],
                        "name": parts[2] if len(parts) >= 3 else "unknown",
                    })
            method = "ps_command"
        except FileNotFoundError:
            method = "unavailable"
        except Exception as e:
            return {"error": str(e), "method": method}

    return {
        "zombie_count": len(zombies),
        "zombies": zombies,
        "method": method,
        "warning": "系统中存在僵尸进程，建议检查父进程" if zombies else "系统无僵尸进程，运行正常",
    }


def get_anomaly_processes():
    """检测异常进程（CPU 或内存占用异常高）"""
    anomalies = []
    try:
        for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent', 'cmdline']):
            try:
                info = proc.info
                if info['cpu_percent'] > 80:
                    anomalies.append({
                        "pid": info['pid'],
                        "name": info['name'],
                        "cpu_percent": info['cpu_percent'],
                        "type": "high_cpu",
                        "suggestion": "建议检查该进程是否存在死循环或挖矿行为",
                    })
                if info['memory_percent'] > 50:
                    anomalies.append({
                        "pid": info['pid'],
                        "name": info['name'],
                        "memory_percent": info['memory_percent'],
                        "type": "high_memory",
                        "suggestion": "可能存在内存泄漏，建议检查应用日志",
                    })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
    except Exception as e:
        return {"error": str(e)}

    return {
        "anomaly_count": len(anomalies),
        "anomalies": anomalies[:15],
    }
