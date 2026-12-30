param([switch]$Rebuild)
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
if (!(Test-Path .env)) {
 $bytes=New-Object byte[] 32
 [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
 "LENS_TOKEN=$([Convert]::ToBase64String($bytes))" | Set-Content -Encoding ascii .env
}
if (!(Test-Path .venv\Scripts\python.exe)) {
 py -3.14 -m venv .venv
 if ($LASTEXITCODE) {throw 'Install Python 3.14 x64 with py launcher'}
}
.venv\Scripts\python -m pip --disable-pip-version-check install -r requirements.txt
if ($LASTEXITCODE) {throw 'Dependency installation failed'}
if (!(Test-Path ui\dist\index.html) -or $Rebuild) {
 Push-Location ui
 try {
  npm.cmd ci --legacy-peer-deps
  if ($LASTEXITCODE) {throw 'npm install failed'}
  npm.cmd run build
  if ($LASTEXITCODE) {throw 'Dashboard build failed'}
 } finally {Pop-Location}
}

