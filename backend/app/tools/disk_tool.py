import psutil
import os


def get_disk_usage():

    path = os.path.abspath(os.sep)

    disk = psutil.disk_usage(path)

    return {
        "total": disk.total,
        "used": disk.used,
        "free": disk.free,
        "percent": disk.percent
    }