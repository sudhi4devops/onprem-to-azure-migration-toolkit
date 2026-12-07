#!/usr/bin/env python3
"""Collect a migration inventory record from a Linux server.

Standard library only, so it runs on any RHEL/Ubuntu host with Python 3.6+:
    sudo python3 collect_linux.py > $(hostname).json
Or fleet-wide with Ansible:
    ansible all -m script -a "discovery/collect_linux.py" --become
"""

import json
import os
import platform
import socket
import subprocess
from datetime import datetime, timezone

KNOWN_WORKLOADS = {
    "httpd": "apache",
    "nginx": "nginx",
    "mysqld": "mysql",
    "mariadb": "mysql",
    "postgres": "postgresql",
    "ora_pmon": "oracle",
    "tnslsnr": "oracle",
    "java": "java",
    "sqlservr": "sqlserver",
    "redis-server": "redis",
}


def run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=30, check=False).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def ip_addresses():
    return run(["hostname", "-I"]).split()


def os_release():
    info = {}
    try:
        with open("/etc/os-release") as fh:
            for line in fh:
                key, _, value = line.strip().partition("=")
                info[key] = value.strip('"')
    except OSError:
        pass
    return info.get("NAME", platform.system()), info.get("VERSION_ID", "")


def memory_gb():
    with open("/proc/meminfo") as fh:
        for line in fh:
            if line.startswith("MemTotal:"):
                return round(int(line.split()[1]) / 1024 / 1024, 1)
    return 0.0


def cpu_utilisation_pct(samples=5):
    """Average CPU busy % over a short window from /proc/stat."""

    def snapshot():
        with open("/proc/stat") as fh:
            values = list(map(int, fh.readline().split()[1:]))
        return values[3] + values[4], sum(values)  # idle + iowait, total

    idle1, total1 = snapshot()
    subprocess.run(["sleep", str(samples)], check=False)
    idle2, total2 = snapshot()
    total = total2 - total1
    return round(100 * (1 - (idle2 - idle1) / total), 1) if total else 0.0


def disks():
    result = []
    for line in run(["df", "-PBG", "-x", "tmpfs", "-x", "devtmpfs", "-x", "overlay"]).splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 6:
            result.append(
                {
                    "mount": parts[5],
                    "size_gb": int(parts[1].rstrip("G")),
                    "used_gb": int(parts[2].rstrip("G")),
                }
            )
    return result


def listening_ports():
    """Ports this server listens on (columns: Netid State Recv-Q Send-Q Local Peer)."""
    ports = set()
    for line in run(["ss", "-lntuH"]).splitlines():
        cols = line.split()
        if len(cols) >= 5:
            port = cols[4].rpartition(":")[2]
            if port.isdigit():
                ports.add(int(port))
    return sorted(ports)


def outbound_dependencies():
    """Established outbound TCP connections: the raw material for dependency mapping."""
    deps = set()
    for line in run(["ss", "-ntH", "state", "established"]).splitlines():
        cols = line.split()
        if len(cols) >= 4:
            peer = cols[3]
            host, _, port = peer.rpartition(":")
            if port.isdigit() and not host.startswith(("127.", "[::1]")):
                deps.add(f"{host.strip('[]')}:{port}")
    return sorted(deps)


def workloads():
    found = set()
    ps = run(["ps", "-eo", "comm="])
    for proc in ps.split():
        for marker, name in KNOWN_WORKLOADS.items():
            if proc.startswith(marker):
                found.add(name)
    return sorted(found)


def main():
    os_name, os_version = os_release()
    record = {
        "hostname": socket.getfqdn(),
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "platform": "linux",
        "os": os_name,
        "os_version": os_version,
        "ip_addresses": ip_addresses(),
        "cpu_cores": os.cpu_count(),
        "cpu_utilisation_pct": cpu_utilisation_pct(),
        "memory_gb": memory_gb(),
        "disks": disks(),
        "listening_ports": listening_ports(),
        "dependencies": outbound_dependencies(),
        "workloads": workloads(),
    }
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
