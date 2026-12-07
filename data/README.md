`azure_vm_skus.csv` holds **sample pay-as-you-go prices** for illustration only.
Replace it with an export from the Azure Retail Prices API for your region before using the cost figures:

```bash
curl "https://prices.azure.com/api/retail/prices?\$filter=serviceName eq 'Virtual Machines' and armRegionName eq 'qatarcentral'"
```
