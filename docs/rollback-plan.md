# Rollback plan

Rollback is possible until users have written significant new data to the Azure copy.

| Trigger | Action |
|---|---|
| Smoke test fails and cannot be fixed inside the window | Roll back |
| Performance > 50% worse than baseline with no quick fix | Roll back |
| Data integrity issue | Roll back immediately and open an incident |

## Steps
1. Announce rollback on the bridge; stop application services in Azure.
2. Point DNS back to the on-prem addresses (TTL is already 300 s).
3. Power on the on-prem servers; start services in dependency order (database → app → web).
4. If any writes happened in Azure, reconcile them back (export changed rows / files) before reopening to users.
5. Run the validation checks against the on-prem endpoints.
6. Record the root cause; reschedule the wave once fixed.
