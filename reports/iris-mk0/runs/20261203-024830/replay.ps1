# Reuses the prepared local venv and compiler; creates a fresh, non-overwriting run.
$ErrorActionPreference = 'Stop'
Set-Location 'C:\Users\kwakm\Desktop\Cusor-Project\IRIS-Model'
$previous = $PSScriptRoot
$run = Join-Path $PWD ('reports/iris-mk0/runs/' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
New-Item -ItemType Directory -Path $run | Out-Null
foreach ($name in @('download.py','kernel_probe.py','check_gate.py','summarize.py')) {
    Copy-Item -LiteralPath (Join-Path $previous $name) -Destination $run
}
@{unix_seconds=[DateTimeOffset]::Now.AddHours(8).ToUnixTimeSeconds()} | ConvertTo-Json | Set-Content "$run/deadline.json"
$python='/home/kwakmw12/.iris-light/training/iris-mk0-b1-venv/bin/python'
$linuxRun=(& wsl -d Ubuntu -- wslpath -a $run).Trim()
$monitor=Start-Job -ScriptBlock {param($repo,$directory) & pwsh -NoProfile -File "$repo/scripts/measure-training.ps1" -Run $directory} -ArgumentList $PWD.Path,$run
try {
    $free=[int]((& nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits).Trim())
    if ($free -lt 14500) { throw "Only $free MiB free VRAM. Free authorized idle runtimes before retrying." }
    & wsl -d Ubuntu -- $python -m src.training.data "$linuxRun/data-validation.json" *> "$run/data-validation.log"
    if ($LASTEXITCODE) { throw 'Data validation failed' }
    & wsl -d Ubuntu -- $python "$linuxRun/kernel_probe.py" *> "$run/kernel-probe.log"
    if ($LASTEXITCODE) { throw 'Kernel validation failed' }
    & wsl -d Ubuntu -- $python "$linuxRun/download.py" *> "$run/download.log"
    if ($LASTEXITCODE) { throw 'Pinned download verification failed' }
    foreach ($phase in @('smoke','maximum')) {
        & wsl -d Ubuntu -- $python -u -m src.training.run --run $linuxRun --phase $phase *> "$run/$phase-console.log"
        if ($LASTEXITCODE) { throw "$phase failed" }
    }
    try { $ollama=Invoke-RestMethod 'http://127.0.0.1:11437/api/ps' -TimeoutSec 3 }
    catch { $ollama=@{models=@(); observation='11437 API unavailable; GPU free-memory guard still applies'} }
    $ollama | ConvertTo-Json -Depth 4 | Set-Content "$run/ollama-reload-check.json"
    & wsl -d Ubuntu -- $python "$linuxRun/check_gate.py" *> "$run/gate-check.log"
    if ($LASTEXITCODE) { throw 'Full training gate failed' }
    & wsl -d Ubuntu -- $python -u -m src.training.run --run $linuxRun --phase train *> "$run/train-console.log"
    if ($LASTEXITCODE) { throw 'Training failed or stopped; inspect checkpoint and logs' }
} finally {
    if (Test-Path "$run/monitor-current.json") {
        $stop=(Get-Content "$run/monitor-current.json" -Raw | ConvertFrom-Json).stop_file
        Set-Content -LiteralPath $stop -Value 'Replay ended'
    }
    Wait-Job $monitor -Timeout 10 | Out-Null
    Receive-Job $monitor
    & wsl -d Ubuntu -- $python "$linuxRun/summarize.py" *> "$run/summary-console.log"
    Write-Output "Results: $run"
}
