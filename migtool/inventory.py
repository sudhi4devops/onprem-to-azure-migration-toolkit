"""Load and normalise inventory records produced by the discovery collectors."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Server:
    hostname: str
    platform: str
    os: str
    os_version: str
    cpu_cores: int
    cpu_utilisation_pct: float
    memory_gb: float
    disks: list[dict] = field(default_factory=list)
    ip_addresses: list[str] = field(default_factory=list)
    listening_ports: list[int] = field(default_factory=list)
    dependencies: list[str] = field(default_factory=list)
    workloads: list[str] = field(default_factory=list)
    iis_sites: list[dict] = field(default_factory=list)
    environment: str = "prod"

    @property
    def short_name(self) -> str:
        return self.hostname.split(".")[0]

    @property
    def total_disk_gb(self) -> int:
        return sum(int(d.get("size_gb", 0)) for d in self.disks)

    @property
    def is_database(self) -> bool:
        return bool({"sqlserver", "oracle", "postgresql", "mysql"} & set(self.workloads))


def load_inventory(path: Path) -> list[Server]:
    """Load every *.json record under `path` (a file or a directory)."""
    files = sorted(path.glob("*.json")) if path.is_dir() else [path]
    servers = []
    known = Server.__dataclass_fields__
    for file in files:
        raw = json.loads(file.read_text(encoding="utf-8-sig"))
        data = {k: v for k, v in raw.items() if k in known}
        data["listening_ports"] = [int(p) for p in data.get("listening_ports", [])]
        servers.append(Server(**data))
    if not servers:
        raise ValueError(f"no inventory records found in {path}")
    return servers
