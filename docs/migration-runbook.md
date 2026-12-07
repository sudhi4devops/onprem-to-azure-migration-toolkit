# On-premises to Azure migration runbook

Five phases. Each phase has an exit gate; don't start the next phase until it is met.

## 1. Discover (1–2 weeks)

| Step | How |
|---|---|
| Inventory every server | `discovery/collect_linux.py` (Ansible `script` module across the fleet) and `discovery/Collect-WindowsInventory.ps1` (GPO/Invoke-Command) |
| Capture utilisation over a business cycle | Run the collectors daily for 2+ weeks, or deploy the Azure Migrate appliance for performance-based data |
| Map dependencies | Established connections from the collectors; confirm with app owners |
| Identify owners and business criticality | CMDB + interviews |

**Exit gate:** every in-scope server has an inventory record, an owner and a criticality rating.

## 2. Assess (1 week)

```bash
python -m migtool assess inventory/ --out reports/
```

- Review each recommendation with the app owner: **Rehost**, **Replatform**, or **Retire**.
- Validate PaaS candidates: Data Migration Assistant (SQL Server → SQL MI), App Service Migration Assistant (IIS).
- Agree licensing: Azure Hybrid Benefit for Windows/SQL, Oracle core counts.

**Exit gate:** signed-off target design and cost estimate per wave.

## 3. Prepare the landing zone

- Hub-and-spoke network, NSGs, logging: see [azure-landing-zone-terraform](https://github.com/sudhi4devops/azure-landing-zone-terraform).
- Hybrid connectivity: site-to-site VPN or ExpressRoute; extend DNS (conditional forwarders both ways).
- Identity: Entra Connect sync; domain controllers in Azure if apps need AD.
- Backup vaults, Defender for Cloud, Azure Policy assignments.

**Exit gate:** a test VM in the spoke can reach on-prem AD/DNS and the internet egress path is approved.

## 4. Migrate wave by wave

For each wave (lowest risk first, as ordered in the assessment):

1. **Replicate**: Azure Migrate server replication, or DMS/log shipping for databases.
2. **Test migration**: boot copies in an isolated test VNet; app owner runs functional tests.
3. **Schedule cutover**: change request approved, users notified, rollback plan agreed (see `rollback-plan.md`).
4. **Cutover**: follow `cutover-checklist.md`.
5. **Hypercare**: 1–2 weeks of heightened monitoring; on-prem servers kept powered off but intact.

## 5. Optimise and decommission

- Right-size after 30 days of Azure Monitor data; buy reservations/savings plans for steady workloads.
- Decommission on-prem servers after hypercare sign-off (wipe, CMDB update, licence recovery).
