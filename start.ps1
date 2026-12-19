$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
docker compose up -d --wait
if ($LASTEXITCODE -ne 0) { throw 'Docker startup failed' }
Write-Host 'Open http://localhost:5173 after containers start. Logs: docker compose logs -f api'
