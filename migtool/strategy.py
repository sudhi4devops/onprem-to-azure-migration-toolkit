"""Pick a migration strategy (the "6 Rs") and Azure target for each server."""

from __future__ import annotations

from dataclasses import dataclass, field

from migtool.inventory import Server

END_OF_LIFE_OS = (
    "centos linux 7",
    "centos 7",
    "oracle linux server 7",
    "red hat enterprise linux 6",
    "windows server 2008",
    "windows server 2012",
)


@dataclass
class Recommendation:
    strategy: str
    target: str
    reasons: list[str] = field(default_factory=list)
    risks: list[str] = field(default_factory=list)


def recommend(server: Server) -> Recommendation:
    workloads = set(server.workloads)
    os_label = f"{server.os} {server.os_version}".lower()
    risks: list[str] = []

    if any(eol in os_label for eol in END_OF_LIFE_OS):
        risks.append(f"{server.os} {server.os_version} is end of life: upgrade during migration or buy ESU")

    if not workloads and server.cpu_utilisation_pct < 2 and set(server.listening_ports) <= {22, 3389}:
        return Recommendation(
            "Retire (review)",
            "Decommission",
            [
                "No application workload detected",
                f"CPU {server.cpu_utilisation_pct}%",
                "Only remote-access ports open",
            ],
            risks,
        )

    if not workloads and 445 in server.listening_ports:
        return Recommendation(
            "Replatform",
            "Azure Files + Azure File Sync",
            ["SMB file server: managed shares remove the VM, backups via Azure Backup"],
            risks + ["Map NTFS permissions to Entra ID / AD DS identity-based access before cutover"],
        )

    if "sqlserver" in workloads:
        return Recommendation(
            "Replatform",
            "Azure SQL Managed Instance",
            [
                "Near 100% SQL Server compatibility (Agent jobs, cross-DB queries, CLR)",
                "PaaS patching and backups",
            ],
            risks + ["Run Azure Data Migration Assistant to confirm feature compatibility"],
        )
    if "oracle" in workloads:
        return Recommendation(
            "Rehost",
            "Azure VM (constrained-vCPU E-series) or Oracle Database@Azure",
            ["Oracle is licensed per core: constrained-vCPU SKUs keep licence count down"],
            risks + ["Check Oracle licensing terms for Azure (2 vCPU = 1 processor licence)"],
        )
    if workloads & {"postgresql", "mysql"}:
        engine = "PostgreSQL" if "postgresql" in workloads else "MySQL"
        return Recommendation(
            "Replatform",
            f"Azure Database for {engine} – Flexible Server",
            ["Managed HA, backups and minor-version patching"],
            risks,
        )
    if "iis" in workloads:
        sites = len(server.iis_sites)
        return Recommendation(
            "Replatform",
            "Azure App Service (Windows)",
            [f"{sites} IIS site(s) detected", "App Service Migration Assistant can move IIS sites directly"],
            risks
            + ["Check for GAC dependencies, COM components and local file writes before moving to PaaS"],
        )
    return Recommendation(
        "Rehost",
        "Azure VM (Azure Migrate server migration)",
        ["Lift-and-shift keeps the OS and application unchanged; modernise after migration"],
        risks,
    )
