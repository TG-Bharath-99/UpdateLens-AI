param([switch]$CheckOnly)
$ErrorActionPreference = 'Stop'
$repo = 'https://github.com/TG-Bharath-99/UpdateLens-AI.git'
$archive = Join-Path $PSScriptRoot 'UpdateLens-GitHub.zip'
if ((Get-FileHash -LiteralPath $archive).Hash -ne '8C294D0FD685B039D318BE6EA2DB3C103B87A26B9C877B59DA6D1B658673E4C7') {
    throw 'The reviewed source archive has changed. Publication stopped.'
}
if ($CheckOnly) { Write-Output "Archive verified for $repo"; return }
$folder = Join-Path $env:TEMP ('UpdateLens-publish-' + [guid]::NewGuid().ToString('N'))
git clone -- $repo $folder
if ($LASTEXITCODE) { throw 'Clone failed. Check GitHub access and repository name.' }
Push-Location $folder
try {
    $refs = @(git ls-remote --heads origin)
    if ($LASTEXITCODE) { throw 'Cannot verify remote branches.' }
    if ($refs.Count -eq 0) {
        git branch -M main
        if ($LASTEXITCODE) { throw 'Cannot select main.' }
    } else {
        $tracked = @(git ls-files)
        if ($LASTEXITCODE -or ($tracked | Where-Object { $_ -notin @('LICENSE','LICENSE.md') })) {
            throw 'Remote already contains project files. No changes pushed.'
        }
    }
    Expand-Archive -LiteralPath $archive -DestinationPath $folder
    git add -- .
    if ($LASTEXITCODE) { throw 'Staging failed.' }
    $files = @(git diff --cached --name-only)
    if ($LASTEXITCODE -or $files.Count -ne 49) { throw 'Expected exactly 49 source files.' }
    git commit -m 'Publish UpdateLens AI Windows monitoring and update impact analyzer'
    if ($LASTEXITCODE) { throw 'Commit failed.' }
    $branch = git branch --show-current
    if ($LASTEXITCODE -or !$branch) { throw 'No active branch.' }
    git push -u origin $branch
    if ($LASTEXITCODE) { throw 'Push failed.' }
    $local = git rev-parse HEAD
    $remote = git ls-remote origin "refs/heads/$branch"
    if ($LASTEXITCODE -or ($remote -split '\s+')[0] -ne $local) { throw 'Could not confirm remote commit.' }
    Write-Output "Published https://github.com/TG-Bharath-99/UpdateLens-AI/commit/$local"
} finally { Pop-Location }
