param([switch]$Native,[switch]$Once,[switch]$NoBrowser)
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
if (!(Test-Path .env)) { & .\setup.ps1 }
$env:LENS_TOKEN=((Get-Content .env | Where-Object {$_ -like 'LENS_TOKEN=*'}) -split '=',2)[1]
if ($Once) {
 .venv\Scripts\python -m agent.client --once
 exit $LASTEXITCODE
}
New-Item -ItemType Directory -Force private | Out-Null
$lockPath=Join-Path $PSScriptRoot 'private\launcher.lock'
try {
 $lock=[IO.File]::Open($lockPath,'OpenOrCreate','ReadWrite','None')
} catch [IO.IOException] {throw 'Launcher already active or lock file unavailable'}
try {
if ((Test-Path private\mode) -and (Get-Content private\mode) -eq 'docker') {
 throw 'Previous Docker session interrupted. Run stop.ps1 first.'
}
Remove-Item -LiteralPath private\stop -ErrorAction SilentlyContinue
$mode='native'
if (!$Native -and (Get-Command docker -ErrorAction SilentlyContinue)) {
 $ErrorActionPreference='Continue'
 docker info *> $null
 $ErrorActionPreference='Stop'
 if (!$LASTEXITCODE) {
  docker compose up -d --build --wait
  if ($LASTEXITCODE) {
   docker compose down
   throw 'Compose failed. Check Docker logs or run start.ps1 -Native'
  }
  $mode='docker'
 }
}
$mode | Set-Content -Encoding ascii private\mode
try {
 .venv\Scripts\python launch.py $mode "$NoBrowser"
 if ($LASTEXITCODE) {throw 'Launcher failed'}
} finally {
 if ($mode -eq 'docker') {docker compose down}
 Remove-Item -LiteralPath private\mode -ErrorAction SilentlyContinue
}
} finally { $lock.Dispose() }

