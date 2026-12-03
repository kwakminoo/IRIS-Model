param([Parameter(Mandatory=$true)][string]$Run)
$ErrorActionPreference = 'Stop'
$Run = (Resolve-Path -LiteralPath $Run).Path
$stopPath = Join-Path $Run "monitor-$PID.stop"
@{pid=$PID; stop_file=$stopPath} | ConvertTo-Json | Set-Content "$Run/monitor-current.json"
$recent = [System.Collections.Generic.Queue[object]]::new()
while (-not (Test-Path $stopPath)) {
    $start = Get-Date
    try {
        $mem = Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory
        $cpu = Get-CimInstance Win32_PerfFormattedData_PerfOS_Processor -Filter "Name='_Total'"
        $disk = Get-CimInstance Win32_PerfFormattedData_PerfDisk_PhysicalDisk -Filter "Name='_Total'"
        $page = Get-CimInstance Win32_PageFileUsage
        $gpu = (& nvidia-smi --query-gpu=memory.used,memory.free,utilization.gpu,temperature.gpu --format=csv,noheader,nounits) -split ', '
        $row = [ordered]@{
            utc=$start.ToUniversalTime().ToString('o'); stage=(Get-Content "$Run/stage.txt" -ErrorAction SilentlyContinue)
            committed_bytes=$mem.CommittedBytes; commit_limit_bytes=$mem.CommitLimit; available_bytes=$mem.AvailableBytes
            pages_input_sec=$mem.PagesInputPersec; pages_output_sec=$mem.PagesOutputPersec
            pagefile_used_mib=($page.CurrentUsage | Measure-Object -Sum).Sum
            cpu_percent=$cpu.PercentProcessorTime; disk_bytes_sec=$disk.DiskBytesPersec; disk_queue=$disk.CurrentDiskQueueLength
            gpu_used_mib=$gpu[0]; gpu_free_mib=$gpu[1]; gpu_util_percent=$gpu[2]; gpu_temp_c=$gpu[3]
        }
        $wslMem = & wsl -d Ubuntu -- cat /proc/meminfo /proc/vmstat
        foreach ($key in @('MemAvailable','SwapTotal','SwapFree')) {
            $line = $wslMem | Where-Object { $_ -match "^${key}:" }
            $row["wsl_${key}_bytes"] = [long](($line -split '\s+')[1]) * 1024
        }
        foreach ($key in @('oom_kill','pswpin','pswpout')) {
            $line = $wslMem | Where-Object { $_ -match "^$key " }
            $row["wsl_$key"] = [long](($line -split '\s+')[1])
        }
        [pscustomobject]$row | Export-Csv "$Run/host-resources-$PID.csv" -Append -NoTypeInformation
        $row | ConvertTo-Json -Compress | Set-Content "$Run/host-latest.json"
        $recent.Enqueue([pscustomobject]$row)
        if ($recent.Count -gt 20) { $null = $recent.Dequeue() }
        if ($mem.CommittedBytes / $mem.CommitLimit -ge 0.88) {
            'Windows commit >=88%' | Set-Content "$Run/STOP_REQUESTED"
        }
        if ($recent.Count -eq 20) {
            $first = $recent.Peek()
            $swapGrowth = $first.wsl_SwapFree_bytes - $row.wsl_SwapFree_bytes
            $paging = @($recent | Where-Object { $_.pages_input_sec -gt 256 -or $_.pages_output_sec -gt 256 }).Count
            if ($swapGrowth -gt 128MB -or ($paging -ge 16 -and $row.pagefile_used_mib-$first.pagefile_used_mib -gt 128)) {
                'Sustained swap/paging growth over 60 seconds' | Set-Content "$Run/STOP_REQUESTED"
            }
            if ($row.wsl_oom_kill -gt $first.wsl_oom_kill) {
                'WSL OOM counter increased' | Set-Content "$Run/STOP_REQUESTED"
            }
        }
    } catch { "$(Get-Date -Format o) $_" | Add-Content "$Run/monitor-errors.log" }
    $remaining = 3000 - ((Get-Date) - $start).TotalMilliseconds
    if ($remaining -gt 0) { Start-Sleep -Milliseconds ([int]$remaining) }
}
