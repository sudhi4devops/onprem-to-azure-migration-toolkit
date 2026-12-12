# On-Premises → Azure Migration Toolkit

![ci](https://github.com/sudhi4devops/onprem-to-azure-migration-toolkit/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python)
![Azure](https://img.shields.io/badge/Azure-Migrate-0078D4?logo=microsoftazure)

Tooling and runbooks for moving a mixed Linux/Windows datacentre estate to Azure:
**discover** servers and their dependencies, **assess** each one (right-sized VM, 6R strategy, PaaS target, cost,
risks), **plan migration waves** from the dependency graph, and **validate the cutover**.

See the generated report for the sample estate: **[docs/sample-report/assessment.md](docs/sample-report/assessment.md)**
(also as [HTML](docs/sample-report/assessment.html) for stakeholders).

## Workflow

```mermaid
flowchart LR
  subgraph Discover
    L[collect_linux.py<br/>RHEL · Oracle Linux · Ubuntu] --> INV[(inventory/*.json)]
    W[Collect-WindowsInventory.ps1<br/>IIS sites · SQL instances] --> INV
  end
  INV --> A[migtool assess]
  A --> S[Right-size<br/>vCPU headroom, memory, disk tiers]
  A --> R[Strategy<br/>Rehost / Replatform / Retire]
  A --> D[Dependency graph<br/>→ migration waves]
  S & R & D --> REP[assessment.md / .html + .csv]
  REP --> M[Azure Migrate replication<br/>test migration · cutover]
  M --> V[migtool.validate<br/>DNS · ports · HTTP]
```

## What the assessment decides

| Detected on the server | Recommendation | Azure target |
|---|---|---|
| SQL Server | Replatform | **Azure SQL Managed Instance** (near-full compatibility) |
| IIS sites | Replatform | **Azure App Service (Windows)**, with PaaS-blocker checks |
| PostgreSQL / MySQL | Replatform | **Azure Database Flexible Server** |
| Oracle | Rehost | **Constrained-vCPU E-series VM** (licence-aware) or Oracle Database@Azure |
| SMB file server | Replatform | **Azure Files + Azure File Sync** |
| Idle, no workload, only SSH/RDP open | Retire (review) | Decommission |
| Anything else | Rehost | Azure VM via Azure Migrate |
| End-of-life OS (CentOS 7, RHEL 6, Windows 2008/2012) | flagged as a risk | upgrade during migration or buy ESU |

**Sizing:** `vCPU = cores × max(utilisation, 20%) × 1.3 headroom` (min 2), memory kept as-is, databases go to
memory-optimised families, low-use dev servers to burstable B-series, disks mapped to Premium SSD tiers.

**Waves:** servers that talk to each other are grouped with union-find so they move together; groups are
ordered lowest risk first (non-production, no databases, smallest).

## Usage

```bash
# 1. Discover (per server, or fleet-wide with Ansible / Invoke-Command)
sudo python3 discovery/collect_linux.py > inventory/$(hostname).json
.\discovery\Collect-WindowsInventory.ps1 | Out-File inventory\$env:COMPUTERNAME.json

# 2. Assess
python -m migtool assess inventory/ --out reports/
python -m migtool assess inventory/ --out reports/ --format html   # self-contained HTML for stakeholders

# 3. After cutover
python -m migtool.validate sample-data/cutover-checks.json
```

## Runbooks

- [Migration runbook](docs/migration-runbook.md): discover → assess → landing zone → waves → optimise
- [Cutover checklist](docs/cutover-checklist.md): T-7, T-1, window, after
- [Rollback plan](docs/rollback-plan.md)

The target network is built with [azure-landing-zone-terraform](https://github.com/sudhi4devops/azure-landing-zone-terraform).

## Quality

25 unit tests (sizing, strategy, wave planning, validation, end-to-end), ruff, PSScriptAnalyzer for the
PowerShell collector, and CI that runs the assessment on the sample estate and publishes the Markdown and HTML reports.

> Prices in `data/azure_vm_skus.csv` are **sample** figures; refresh from the Azure Retail Prices API for your region.

## License

MIT
