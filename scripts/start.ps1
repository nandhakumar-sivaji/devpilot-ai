<#
.SYNOPSIS
  Starts the database, then the API, the agent worker and the website, and checks that each one answers.
.PARAMETER Production
  Builds the website and serves the optimized version. Faster pages and less memory, but no live reload.
#>
param([switch]$Production)
. "$PSScriptRoot\common.ps1"

$settings = Get-RootSettings
$apiPort = [int]$settings['API_PORT']
$webPort = [int]$settings['WEB_PORT']
if (-not (Test-Path $VenvPython) -or -not (Test-Path (Join-Path $WebDir 'node_modules'))) {
    Stop-WithError 'Dependencies are missing. Run scripts\setup.ps1 first.'
}
New-Item -ItemType Directory -Force $LogDir, $PidDir | Out-Null

Write-Step 'Checking the database and Redis'
Start-Database
Test-Redis

function Start-App([string]$Name, [int]$Port, [string]$File, [string]$Arguments, [string]$Folder) {
    if (Get-AppProcess $Name) { Write-Ok "$Name is already running"; return }
    if ($Port -and (Test-Port $Port)) {
        Stop-WithError "Port $Port is used by another program. Close it, or change the port in .env."
    }
    $process = Start-Process $File -ArgumentList $Arguments -WorkingDirectory $Folder -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput (Join-Path $LogDir "$Name.log") -RedirectStandardError (Join-Path $LogDir "$Name.error.log")
    Write-Utf8 (Join-Path $PidDir "$Name.pid") "$($process.Id) $($process.StartTime.Ticks)"
}

function Confirm-App([string]$Name, [string]$Url, [int]$Seconds) {
    if (-not (Wait-Url $Url $Seconds)) { Stop-WithError "$Name did not answer at $Url. See .local\logs\$Name.error.log." }
    Write-Ok "$Name answers at $Url"
}

Write-Step 'Starting the API'
# The website reuses connections for a few seconds, so the API must keep them open for longer.
$reload = if ($Production) { '' } else { ' --reload --reload-dir app' }
Start-App 'api' $apiPort $VenvPython "-m uvicorn app.main:app --host 127.0.0.1 --port $apiPort --timeout-keep-alive 75$reload" $ApiDir
Confirm-App 'api' "http://127.0.0.1:$apiPort/api/v1/health/ready" 60

Write-Step 'Starting the agent worker'
Start-App 'worker' 0 $VenvPython '-m app.worker' $ApiDir
$workerReady = $false
$deadline = (Get-Date).AddSeconds(90)
while (-not $workerReady -and (Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 1
    try { $workerReady = (Invoke-RestMethod "http://127.0.0.1:$apiPort/api/v1/health/ready" -TimeoutSec 10).checks.worker -eq 'ok' } catch { }
}
if (-not $workerReady) { Stop-WithError 'The agent worker did not start. See .local\logs\worker.error.log.' }
Write-Ok 'worker is ready for agent runs'
if (-not (Read-EnvFile (Join-Path $ApiDir '.env'))['OPENAI_API_KEY']) {
    Write-Host '    NOTE  OPENAI_API_KEY is empty in api\.env, so the assistants cannot produce results yet.' -ForegroundColor Yellow
}

Write-Step 'Starting the website'
$node = (Get-Command node).Source
$next = 'node_modules\next\dist\bin\next'
if (-not (Get-AppProcess 'web')) {
    if ($Production) {
        Push-Location $WebDir
        try { Invoke-Native 'Building the website' { & $node $next build } } finally { Pop-Location }
    }
    $mode = if ($Production) { 'start' } else { 'dev' }
    Start-App 'web' $webPort $node "$next $mode -H localhost -p $webPort" $WebDir
}
Confirm-App 'web' "http://localhost:$webPort/" 180

Write-Host ''
Write-Host "  Website    http://localhost:$webPort"
Write-Host "  Dashboard  http://localhost:$webPort/dashboard"
Write-Host "  API docs   http://localhost:$apiPort/docs"
Write-Host '  Sign in with DEMO_USER_EMAIL and DEMO_USER_PASSWORD from api\.env.'
Write-Host '  Stop everything with scripts\stop.ps1.'
exit 0
