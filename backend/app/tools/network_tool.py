import psutil


def get_network_connections():

    connections = psutil.net_connections()

    result = []

    for conn in connections[:20]:

        result.append({
            "status": str(conn.status),
            "local_address": str(conn.laddr),
            "pid": conn.pid
        })

    return result