# Runs every check. Add -E2E to include the browser tests.
param([switch]$E2E)
. "$PSScriptRoot\common.ps1"

Start-Database
Test-Redis
$failed = @()
function Invoke-Check([string]$Name, [string]$Folder, [scriptblock]$Command) {
    Write-Step $Name
    Push-Location $Folder
    $ErrorActionPreference = 'Continue'
    & $Command
    if ($LASTEXITCODE -ne 0) { $script:failed += $Name } else { Write-Ok $Name }
    Pop-Location
}
Invoke-Check 'API lint' $ApiDir { & $VenvPython -m ruff check . }
Invoke-Check 'API format' $ApiDir { & $VenvPython -m ruff format --check . }
Invoke-Check 'API types' $ApiDir { & $VenvPython -m mypy }
Invoke-Check 'API tests' $ApiDir { & $VenvPython -m pytest }
Invoke-Check 'Models match migrations' $ApiDir { & $VenvPython -m alembic check }
Invoke-Check 'Web lint' $WebDir { npm run lint }
Invoke-Check 'Web types' $WebDir { npm run typecheck }
Invoke-Check 'Web format' $WebDir { npm run format:check }
Invoke-Check 'Web unit tests' $WebDir { npm test }
if ($E2E) { Invoke-Check 'Browser tests' $WebDir { npm run e2e } }

if ($failed.Count) { Stop-WithError "Failed: $($failed -join ', ')" }
Write-Step 'All checks passed'
exit 0
