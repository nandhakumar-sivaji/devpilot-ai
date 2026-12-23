# Adds the local demo account and sample data. Does nothing when they already exist.
. "$PSScriptRoot\common.ps1"
Write-Step 'Adding the demo account and sample data'
Start-Database
Push-Location $BackendDir
try { Invoke-Native 'Seeding' { & $VenvPython -m app.seed } } finally { Pop-Location }
exit 0
