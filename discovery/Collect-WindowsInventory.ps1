<#
.SYNOPSIS
    Collects a migration inventory record from a Windows server (IIS, SQL Server, resources, dependencies).
.EXAMPLE
    .\Collect-WindowsInventory.ps1 | Out-File "$env:COMPUTERNAME.json" -Encoding utf8
#>
[CmdletBinding()]
param(
    [int]$SampleSeconds = 5
)

$ErrorActionPreference = 'Stop'

$os = Get-CimInstance -ClassName Win32_OperatingSystem
$cs = Get-CimInstance -ClassName Win32_ComputerSystem
$cpu = (Get-Counter '\Processor(_Total)\% Processor Time' -SampleInterval 1 -MaxSamples $SampleSeconds).CounterSamples |
    Measure-Object -Property CookedValue -Average

$disks = Get-CimInstance -ClassName Win32_LogicalDisk -Filter 'DriveType=3' | ForEach-Object {
    [pscustomobject]@{
        mount   = $_.DeviceID
        size_gb = [math]::Round($_.Size / 1GB)
        used_gb = [math]::Round(($_.Size - $_.FreeSpace) / 1GB)
    }
}

$ips = Get-NetIPAddress -AddressFamily IPv4 |
    Where-Object { $_.IPAddress -ne '127.0.0.1' } |
    Select-Object -ExpandProperty IPAddress

$ports = Get-NetTCPConnection -State Listen | Select-Object -ExpandProperty LocalPort -Unique | Sort-Object

$dependencies = Get-NetTCPConnection -State Established |
    Where-Object { $_.RemoteAddress -notin @('127.0.0.1', '::1') } |
    ForEach-Object { "$($_.RemoteAddress):$($_.RemotePort)" } |
    Sort-Object -Unique

$workloads = [System.Collections.Generic.List[string]]::new()
$iisSites = @()
if (Get-Service -Name W3SVC -ErrorAction SilentlyContinue) {
    $workloads.Add('iis')
    Import-Module WebAdministration -ErrorAction SilentlyContinue
    if (Get-Command Get-Website -ErrorAction SilentlyContinue) {
        $iisSites = Get-Website | ForEach-Object {
            [pscustomobject]@{
                name     = $_.Name
                state    = $_.State
                bindings = ($_.Bindings.Collection | ForEach-Object { $_.bindingInformation })
                app_pool = $_.ApplicationPool
                path     = $_.PhysicalPath
            }
        }
    }
}

$sqlInstances = Get-Service -Name 'MSSQL*' -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -match '^MSSQL(\$|SERVER$)' } |
    Select-Object -ExpandProperty Name
if ($sqlInstances) { $workloads.Add('sqlserver') }
if (Get-Service -Name 'OracleService*' -ErrorAction SilentlyContinue) { $workloads.Add('oracle') }

[pscustomobject]@{
    hostname            = "$($cs.DNSHostName).$($cs.Domain)"
    collected_at        = (Get-Date).ToUniversalTime().ToString('o')
    platform            = 'windows'
    os                  = $os.Caption
    os_version          = $os.Version
    ip_addresses        = @($ips)
    cpu_cores           = $cs.NumberOfLogicalProcessors
    cpu_utilisation_pct = [math]::Round($cpu.Average, 1)
    memory_gb           = [math]::Round($cs.TotalPhysicalMemory / 1GB, 1)
    disks               = @($disks)
    listening_ports     = @($ports)
    dependencies        = @($dependencies)
    workloads           = @($workloads)
    iis_sites           = @($iisSites)
    sql_instances       = @($sqlInstances)
} | ConvertTo-Json -Depth 5
