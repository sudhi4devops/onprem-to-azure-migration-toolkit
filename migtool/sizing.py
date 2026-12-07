"""Right-size on-premises servers to Azure VM SKUs and managed disks."""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from pathlib import Path

from migtool.inventory import Server

HOURS_PER_MONTH = 730
HEADROOM = 1.3  # 30% buffer over observed peak
MIN_CPU_UTILISATION = 20  # never size below 20% of the current cores

# Premium SSD v1 tiers: (max size GB, tier, sample USD/month)
DISK_TIERS = [
    (64, "P6", 10.21),
    (128, "P10", 19.71),
    (256, "P15", 38.02),
    (512, "P20", 73.22),
    (1024, "P30", 135.17),
    (2048, "P40", 259.05),
    (4096, "P50", 495.57),
]


@dataclass(frozen=True)
class Sku:
    name: str
    family: str
    vcpu: int
    memory_gb: float
    usd_per_hour: float

    @property
    def usd_per_month(self) -> float:
        return round(self.usd_per_hour * HOURS_PER_MONTH, 2)


@dataclass(frozen=True)
class SizingResult:
    sku: Sku
    required_vcpu: int
    required_memory_gb: float
    disks: list[tuple[str, str, float]]  # (mount, tier, usd/month)

    @property
    def monthly_cost(self) -> float:
        return round(self.sku.usd_per_month + sum(d[2] for d in self.disks), 2)


def load_skus(path: Path) -> list[Sku]:
    with path.open(newline="") as fh:
        return [
            Sku(r["sku"], r["family"], int(r["vcpu"]), float(r["memory_gb"]), float(r["usd_per_hour"]))
            for r in csv.DictReader(fh)
        ]


def required_vcpu(server: Server) -> int:
    utilisation = max(server.cpu_utilisation_pct, MIN_CPU_UTILISATION) / 100
    return max(2, math.ceil(server.cpu_cores * utilisation * HEADROOM))


def preferred_families(server: Server) -> list[str]:
    if "oracle" in server.workloads:
        return ["memory-constrained", "memory"]
    if server.is_database:
        return ["memory"]
    if server.cpu_utilisation_pct < 10 and server.environment != "prod":
        return ["burstable", "general"]
    return ["general", "compute", "memory"]


def disk_tier(size_gb: int) -> tuple[str, float]:
    for max_gb, tier, price in DISK_TIERS:
        if size_gb <= max_gb:
            return tier, price
    raise ValueError(f"disk of {size_gb} GB is larger than the largest supported tier")


def size_server(server: Server, skus: list[Sku]) -> SizingResult:
    vcpu = required_vcpu(server)
    memory = server.memory_gb  # memory is not down-sized without utilisation history
    for family in preferred_families(server):
        candidates = [s for s in skus if s.family == family and s.vcpu >= vcpu and s.memory_gb >= memory]
        if candidates:
            sku = min(candidates, key=lambda s: (s.usd_per_hour, s.vcpu))
            break
    else:
        raise ValueError(f"no SKU fits {server.hostname}: {vcpu} vCPU / {memory} GB")
    disks = [(d["mount"], *disk_tier(int(d["size_gb"]))) for d in server.disks]
    return SizingResult(sku, vcpu, memory, disks)
