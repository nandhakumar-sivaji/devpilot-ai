# Applies all pending database migrations.
. "$PSScriptRoot\common.ps1"
Write-Step 'Applying database migrations'
Start-Database
Push-Location $BackendDir
try { Invoke-Native 'Database migration' { & $VenvPython -m alembic upgrade head } } finally { Pop-Location }
Write-Ok 'Database schema is up to date'
exit 0
