# Haru-4B local demo (Windows). Needs ~12 GB VRAM. Wired mic/headphones recommended.
$ErrorActionPreference = "Stop"
$HaruRoot = Join-Path $PSScriptRoot "Haru\haru"
$Python = Join-Path $HaruRoot ".venv\Scripts\python.exe"
$Model = Join-Path $PSScriptRoot "models\Haru-4B"

if (-not (Test-Path $Python)) {
    throw "Haru venv missing. Expected: $Python"
}
if (-not (Test-Path $Model)) {
    throw "Haru weights missing. Expected: $Model"
}

Set-Location $HaruRoot
Write-Host "Starting Haru on http://localhost:8998 ..."
& $Python -m haru.server --hf-repo $Model
