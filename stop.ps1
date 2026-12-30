Set-Location $PSScriptRoot
New-Item -ItemType Directory -Force private | Out-Null
'stop' | Set-Content private\stop
for ($i=0; $i -lt 20 -and (Test-Path private\mode); $i++) {Start-Sleep 1}
if (Test-Path private\mode) {
 if ((Get-Content private\mode) -eq 'docker') {docker compose down}
 Remove-Item -LiteralPath private\mode
}
