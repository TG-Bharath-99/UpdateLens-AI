$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
if (Test-Path private\mode) {throw 'Stop the existing launcher first'}
if (!(Test-Path .env)) {throw 'Run setup.ps1 first'}
docker info --format '{{.ServerVersion}}'
if ($LASTEXITCODE) {throw 'Docker Engine unavailable to this PowerShell session. Check docker version in a user terminal.'}
docker compose config -q
if ($LASTEXITCODE) {throw 'Check setup'}
docker compose build
if ($LASTEXITCODE) {throw 'Image build failed'}
$probe='/data/verification-'+[guid]::NewGuid().ToString('N')
try {
 docker compose up -d --wait
 if ($LASTEXITCODE) {throw 'Docker startup failed'}
 $site='http://127.0.0.1:8766'
 if ((Invoke-WebRequest -UseBasicParsing $site).Content -notmatch 'UpdateLens') {throw 'Dashboard missing'}
 $started=[DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
 & powershell.exe -NoProfile -File .\start.ps1 -Once
 if ($LASTEXITCODE) {throw 'Host capture failed'}
 $url='http://127.0.0.1:8766/api/report'
 $before=(Invoke-RestMethod $url).rows[-1].time
 if (!$before -or $before -lt $started) {throw 'No fresh host telemetry through frontend proxy'}
 if ((Invoke-RestMethod 'http://127.0.0.1:8765/api/report').rows[-1].time -ne $before) {throw 'Proxy mismatch'}
 if ((Invoke-WebRequest -UseBasicParsing "$site/api/report.csv").Content -notmatch 'Snapshot') {throw 'CSV export failed'}
 & powershell.exe -NoProfile -File .\start.ps1 -Once
 if ($LASTEXITCODE) {throw 'Second host capture failed'}
 $report=Invoke-RestMethod $url
 $after=$report.rows[-1].time
 if (!$report.scan -or $after -le $before) {throw 'Enhanced report or second observation missing'}
 $pair="$site/api/compare?before=$before&after=$after"
 if ((Invoke-RestMethod $pair).metrics.Count -lt 2) {throw 'Immediate comparison failed'}
 docker compose exec -T -w /tmp backend python -m pytest /app/tests -p no:cacheprovider -q
 if ($LASTEXITCODE) {throw 'Container tests failed'}
 docker compose exec -T -w /tmp backend python /app/tests/persistence.py create $probe
 if ($LASTEXITCODE) {throw 'Isolated model generation failed'}
 docker compose up -d --force-recreate --wait
 if ($LASTEXITCODE) {throw 'Recreation failed'}
 if ((Invoke-RestMethod $url).rows[-1].time -ne $after) {throw 'Persistence check failed'}
 if ((Invoke-RestMethod $pair).before.time -ne $before) {throw 'Stored pair failed to reload'}
 docker compose exec -T -w /tmp backend python /app/tests/persistence.py check $probe
 if ($LASTEXITCODE) {throw 'Model persistence check failed'}
 Write-Output 'Docker checks passed'
} finally {docker compose down}
