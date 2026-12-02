$root = $PSScriptRoot
$env:TEMP = Join-Path $root ".train-tmp"
$env:TMP = $env:TEMP
$env:HF_HOME = Join-Path $root ".hf-cache"

New-Item -ItemType Directory -Force -Path $env:TEMP, $env:HF_HOME | Out-Null
& (Join-Path $root ".venv-train\Scripts\Activate.ps1")

Write-Host "IRIS training environment active: $root\.venv-train"
