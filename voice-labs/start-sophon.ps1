# Launch Sophon Flash 4B inside WSL Ubuntu (fp8, 16 GB VRAM).
$ErrorActionPreference = "Stop"
Write-Host "Starting Sophon in WSL (first boot can take 10-15 min)..."
wsl -d Ubuntu -- bash -lc 'bash ~/voice-labs/start-sophon.sh'
