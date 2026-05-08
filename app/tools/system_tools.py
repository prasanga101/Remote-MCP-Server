import psutil

def get_cpu_info():
    return {
        "cpu_percent": psutil.cpu_percent(interval=1)
        }

def get_memory_info():
    mem = psutil.virtual_memory()
    return {
        "total": mem.total,
        "available": mem.available,
        "percent": mem.percent,
        "used": mem.used,
        "free": mem.free
    }
def get_disk_info():
    disk = psutil.disk_usage('/')
    return {
        "total": disk.total,
        "used": disk.used,
        "free": disk.free,
        "percent": disk.percent
    }

def get_system_info():
    cpu = get_cpu_info()
    memory = get_memory_info()
    disk = get_disk_info()
    return {
        "cpu": cpu,
        "memory": memory,
        "disk": disk
    }
