# Azure migration assessment

**Servers assessed:** 11 · **Waves:** 5 · **Estimated run cost (IaaS sizing):** $3,347.72/month

> Prices are sample figures from `data/azure_vm_skus.csv`; refresh them for your region.

## Strategy mix

| Strategy | Servers |
|---|---|
| Rehost | 5 |
| Replatform | 5 |
| Retire (review) | 1 |

## Wave 1

| Server | Workloads | Strategy | Azure target | VM size (IaaS) | $/month |
|---|---|---|---|---|---|
| devbox01 | nginx | Rehost | Azure VM (Azure Migrate server migration) | Standard_D4s_v5 (4 vCPU / 16 GB) | 178.18 |

## Wave 2

| Server | Workloads | Strategy | Azure target | VM size (IaaS) | $/month |
|---|---|---|---|---|---|
| files01 | – | Replatform | Azure Files + Azure File Sync | Standard_D4s_v5 (4 vCPU / 16 GB) | 418.92 |

**Risks / actions**

- **files01**: Microsoft Windows Server 2012 R2 Standard 6.3.9600 is end of life: upgrade during migration or buy ESU
- **files01**: Map NTFS permissions to Entra ID / AD DS identity-based access before cutover

## Wave 3

| Server | Workloads | Strategy | Azure target | VM size (IaaS) | $/month |
|---|---|---|---|---|---|
| jump01 | – | Retire (review) | Decommission | – | 0.00 |

## Wave 4

| Server | Workloads | Strategy | Azure target | VM size (IaaS) | $/month |
|---|---|---|---|---|---|
| hr-app01 | nginx | Rehost | Azure VM (Azure Migrate server migration) | Standard_D2s_v5 (2 vCPU / 8 GB) | 80.29 |
| pg01 | postgresql | Replatform | Azure Database for PostgreSQL – Flexible Server | Standard_E2s_v5 (2 vCPU / 16 GB) | 175.41 |

**Risks / actions**

- **pg01**: CentOS Linux 7 is end of life: upgrade during migration or buy ESU

## Wave 5

| Server | Workloads | Strategy | Azure target | VM size (IaaS) | $/month |
|---|---|---|---|---|---|
| app01 | java | Rehost | Azure VM (Azure Migrate server migration) | Standard_D8s_v5 (8 vCPU / 32 GB) | 328.55 |
| app02 | java | Rehost | Azure VM (Azure Migrate server migration) | Standard_D8s_v5 (8 vCPU / 32 GB) | 328.55 |
| ora01 | oracle | Rehost | Azure VM (constrained-vCPU E-series) or Oracle Database@Azure | Standard_E8-4s_v5 (4 vCPU / 64 GB) | 513.30 |
| sql01 | sqlserver | Replatform | Azure SQL Managed Instance | Standard_E16s_v5 (16 vCPU / 128 GB) | 928.74 |
| web01 | iis | Replatform | Azure App Service (Windows) | Standard_D4s_v5 (4 vCPU / 16 GB) | 197.89 |
| web02 | iis | Replatform | Azure App Service (Windows) | Standard_D4s_v5 (4 vCPU / 16 GB) | 197.89 |

**Risks / actions**

- **ora01**: Oracle Linux Server 7.9 is end of life: upgrade during migration or buy ESU
- **ora01**: Check Oracle licensing terms for Azure (2 vCPU = 1 processor licence)
- **sql01**: Run Azure Data Migration Assistant to confirm feature compatibility
- **web01**: Check for GAC dependencies, COM components and local file writes before moving to PaaS
- **web02**: Check for GAC dependencies, COM components and local file writes before moving to PaaS
