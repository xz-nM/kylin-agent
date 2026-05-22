import subprocess
import re


def get_service_status(service_name: str = None):
    """获取 systemd 服务状态"""
    try:
        if service_name:
            result = subprocess.run(
                ["systemctl", "status", service_name],
                capture_output=True, text=True, timeout=10
            )
            output = result.stdout + result.stderr
            active_match = re.search(r"Active:\s*(\S+)", output)
            return {
                "service": service_name,
                "active": active_match.group(1) if active_match else "unknown",
                "details": output[:500]
            }
        else:
            result = subprocess.run(
                ["systemctl", "list-units", "--type=service", "--all", "--no-pager"],
                capture_output=True, text=True, timeout=10
            )
            lines = result.stdout.strip().split("\n")
            services = []
            for line in lines[1:]:
                parts = line.split()
                if len(parts) >= 3:
                    services.append({
                        "name": parts[0],
                        "load": parts[1],
                        "active": parts[2]
                    })
            return {"services": services[:50], "total": len(services)}
    except Exception as e:
        return {"error": str(e)}


def start_service(service_name: str):
    """启动服务"""
    try:
        result = subprocess.run(
            ["systemctl", "start", service_name],
            capture_output=True, text=True, timeout=30
        )
        return {
            "service": service_name,
            "action": "start",
            "success": result.returncode == 0,
            "message": result.stderr or "启动成功"
        }
    except Exception as e:
        return {"error": str(e)}


def stop_service(service_name: str):
    """停止服务"""
    try:
        result = subprocess.run(
            ["systemctl", "stop", service_name],
            capture_output=True, text=True, timeout=30
        )
        return {
            "service": service_name,
            "action": "stop",
            "success": result.returncode == 0,
            "message": result.stderr or "停止成功"
        }
    except Exception as e:
        return {"error": str(e)}


def restart_service(service_name: str):
    """重启服务"""
    try:
        result = subprocess.run(
            ["systemctl", "restart", service_name],
            capture_output=True, text=True, timeout=30
        )
        return {
            "service": service_name,
            "action": "restart",
            "success": result.returncode == 0,
            "message": result.stderr or "重启成功"
        }
    except Exception as e:
        return {"error": str(e)}


def get_zombie_processes():
    """检测僵尸进程"""
    try:
        result = subprocess.run(
            ["ps", "-eo", "pid,stat,comm"],
            capture_output=True, text=True, timeout=10
        )
        zombies = []
        for line in result.stdout.strip().split("\n")[1:]:
            parts = line.split()
            if len(parts) >= 3 and "Z" in parts[1]:
                zombies.append({
                    "pid": parts[0],
                    "state": parts[1],
                    "name": parts[2]
                })
        return {
            "zombie_count": len(zombies),
            "zombies": zombies
        }
    except Exception as e:
        return {"error": str(e)}
