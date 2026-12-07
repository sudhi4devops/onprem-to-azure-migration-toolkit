# Cutover checklist

## T-7 days
- [ ] Change request approved; business sign-off recorded
- [ ] Test migration passed and signed off by the app owner
- [ ] Lower DNS TTL for every migrated name to 300 seconds
- [ ] Rollback plan reviewed (`rollback-plan.md`)
- [ ] Monitoring and alerts configured for the Azure resources

## T-1 day
- [ ] Replication healthy, delta sync under 15 minutes
- [ ] Final backups of on-prem servers taken and verified
- [ ] Firewall rules / NSGs for the new IPs in place
- [ ] Communication sent to users with the maintenance window

## Cutover (window)
- [ ] Stop application services on-prem; confirm no active sessions
- [ ] Final replication / log backup applied
- [ ] Start the migrated VMs / switch the PaaS endpoint online
- [ ] Update DNS records (A/CNAME) to the Azure addresses
- [ ] Run `python -m migtool.validate cutover-checks.json`; all checks PASS
- [ ] App owner smoke test: log in, run a key transaction
- [ ] Go / no-go decision recorded **(rollback point)**

## After
- [ ] Shut down (don't delete) on-prem servers
- [ ] Watch dashboards and error rates for 24 hours
- [ ] Restore DNS TTL to normal after 48 hours
- [ ] Close the change with lessons learned
