import psutil
import platform
import subprocess
import os


def get_system_info():
    """获取完整的系统信息"""
    info = {
        "os": platform.system(),
        "os_version": get_os_version(),
        "hostname": platform.node(),
        "architecture": get_architecture(),
        "kernel": platform.release(),
    }

    # CPU
    info["cpu"] = {
        "percent": psutil.cpu_percent(interval=0.5),
        "count": psutil.cpu_count(),
        "load_avg": [round(x, 2) for x in psutil.getloadavg()],
        "frequency": psutil.cpu_freq()._asdict() if psutil.cpu_freq() else None
    }

    # Memory
    mem = psutil.virtual_memory()
    info["memory"] = {
        "total": mem.total,
        "available": mem.available,
        "used": mem.used,
        "percent": mem.percent
    }

    # Swap
    swap = psutil.swap_memory()
    info["swap"] = {
        "total": swap.total,
        "used": swap.used,
        "free": swap.free,
        "percent": swap.percent
    }

    # Disk
    disk = psutil.disk_usage(os.path.abspath(os.sep))
    info["disk"] = {
        "total": disk.total,
        "used": disk.used,
        "free": disk.free,
        "percent": disk.percent
    }

    # Network
    net = psutil.net_io_counters()
    info["network"] = {
        "bytes_sent": net.bytes_sent,
        "bytes_recv": net.bytes_recv,
        "packets_sent": net.packets_sent,
        "packets_recv": net.packets_recv
    }

    # Processes
    info["process"] = {
        "total": len(psutil.pids()),
        "running": get_running_process_count()
    }

    return info


def get_os_version():
    """获取操作系统版本信息"""
    try:
        # 麒麟系统版本检测
        if os.path.exists("/etc/kylin-release"):
            with open("/etc/kylin-release", "r") as f:
                return f.read().strip()
        if os.path.exists("/etc/os-release"):
            with open("/etc/os-release", "r") as f:
                for line in f:
                    if line.startswith("PRETTY_NAME="):
                        return line.split("=", 1)[1].strip().strip('"')
        return platform.version() or platform.platform()
    except Exception:
        return platform.platform()


def get_architecture():
    """获取架构信息"""
    arch = platform.machine()
    info = {"machine": arch}

    try:
        # 检测 LoongArch
        if "loongarch" in arch.lower() or "loong" in arch.lower():
            info["is_loongarch"] = True
            lscpu = subprocess.run(
                ["lscpu"], capture_output=True, text=True, timeout=5
            )
            for line in lscpu.stdout.split("\n"):
                if "Model name" in line or "CPU" in line:
                    info["cpu_model"] = line.split(":")[1].strip() if ":" in line else ""
                    break
        else:
            info["is_loongarch"] = False

        info["arch_details"] = arch
    except Exception:
        info["is_loongarch"] = "loong" in arch.lower()

    return info


def get_running_process_count():
    """获取运行中的进程数量"""
    count = 0
    for proc in psutil.process_iter(['status']):
        try:
            if proc.info['status'] == 'running':
                count += 1
        except Exception:
            continue
    return count
