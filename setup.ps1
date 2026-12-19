$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (!(Test-Path .env)) {
  $a = [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
  $b = [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
  @("POSTGRES_PASSWORD=$a", "NEXUS_SECRET=$b") | Set-Content .env -Encoding ascii
}
docker compose build
if ($LASTEXITCODE -ne 0) { throw 'Docker build failed' }
