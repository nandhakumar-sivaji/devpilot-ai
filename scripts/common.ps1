# Shared helpers for the DevPilot AI scripts. Dot-source this file; do not run it directly.
$ErrorActionPreference = 'Stop'

$Root = Split-Path -Parent $PSScriptRoot
$LocalDir = Join-Path $Root '.local'
$PgData = Join-Path $LocalDir 'pgdata'
$LogDir = Join-Path $LocalDir 'logs'
$PidDir = Join-Path $LocalDir 'pids'
$ApiDir = Join-Path $Root 'api'
$WebDir = Join-Path $Root 'web'
$VenvPython = Join-Path $ApiDir '.venv\Scripts\python.exe'

function Write-Step([string]$Message) { Write-Host "==> $Message" -ForegroundColor Cyan }
function Write-Ok([string]$Message) { Write-Host "    OK  $Message" -ForegroundColor Green }
function Stop-WithError([string]$Message) {
    Write-Host "    ERROR  $Message" -ForegroundColor Red
    exit 1
}

function Read-EnvFile([string]$Path) {
    $values = @{}
    if (Test-Path $Path) {
        foreach ($line in Get-Content -LiteralPath $Path -Encoding UTF8) {
            if ($line -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$') {
                $values[$Matches[1]] = $Matches[2].Trim().Trim('"').Trim("'")
            }
        }
    }
    return $values
}

function New-Secret([int]$Bytes = 32) {
    $buffer = New-Object byte[] $Bytes
    $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
    $rng.GetBytes($buffer)
    $rng.Dispose()
    return ([BitConverter]::ToString($buffer) -replace '-', '').ToLower()
}

function Write-Utf8([string]$Path, [string]$Content) {
    [IO.File]::WriteAllText($Path, $Content, (New-Object Text.UTF8Encoding($false)))
}

function Invoke-Native([string]$What, [scriptblock]$Command) {
    # Windows PowerShell turns native stderr into errors, so rely on the exit code only.
    $previous = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    & $Command
    $code = $LASTEXITCODE
    $ErrorActionPreference = $previous
    if ($code -ne 0) { Stop-WithError "$What failed (exit code $code)." }
}

function Test-Port([int]$Port) {
    $client = New-Object Net.Sockets.TcpClient
    try { $client.Connect('127.0.0.1', $Port); return $true } catch { return $false } finally { $client.Dispose() }
}

function Wait-Url([string]$Url, [int]$Seconds) {
    $deadline = (Get-Date).AddSeconds($Seconds)
    while ((Get-Date) -lt $deadline) {
        try {
            $response = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 10
            if ($response.StatusCode -eq 200) { return $true }
        } catch { }
        Start-Sleep -Milliseconds 700
    }
    return $false
}

function Get-PgBin {
    if ($env:DEVPILOT_PG_BIN) { return $env:DEVPILOT_PG_BIN }
    $found = Get-ChildItem 'C:\Program Files\PostgreSQL' -Directory -ErrorAction SilentlyContinue |
        Where-Object { Test-Path (Join-Path $_.FullName 'bin\initdb.exe') } |
        Sort-Object { [int]($_.Name -replace '\D', '') } -Descending | Select-Object -First 1
    if ($found) { return (Join-Path $found.FullName 'bin') }
    $command = Get-Command initdb -ErrorAction SilentlyContinue
    if ($command) { return (Split-Path -Parent $command.Source) }
    Stop-WithError 'PostgreSQL programs not found. Install PostgreSQL 15 or newer, or set DEVPILOT_PG_BIN to its bin folder.'
}

function Get-RootSettings {
    $values = Read-EnvFile (Join-Path $Root '.env')
    if ($values.Count -eq 0) { Stop-WithError 'No .env file found. Run scripts\setup.ps1 first.' }
    return $values
}

function Start-Database {
    $settings = Get-RootSettings
    $port = [int]$settings['POSTGRES_PORT']
    $bin = Get-PgBin
    if (-not (Test-Path (Join-Path $PgData 'PG_VERSION'))) {
        Stop-WithError 'The DevPilot database has not been created. Run scripts\setup.ps1 first.'
    }
    & (Join-Path $bin 'pg_ctl.exe') status -D $PgData | Out-Null
    if ($LASTEXITCODE -ne 0) {
        if (Test-Port $port) { Stop-WithError "Port $port is used by another program. Change POSTGRES_PORT in .env and DATABASE_URL in api\.env." }
        New-Item -ItemType Directory -Force $LogDir | Out-Null
        # Start-Process keeps the server from inheriting this console's output handles.
        $arguments = "start -w -D `"$PgData`" -l `"$(Join-Path $LogDir 'postgres.log')`" -o `"-p $port`""
        $process = Start-Process (Join-Path $bin 'pg_ctl.exe') -ArgumentList $arguments -WindowStyle Hidden -PassThru
        $null = $process.Handle
        if (-not $process.WaitForExit(60000) -or $process.ExitCode -ne 0) {
            Stop-WithError "PostgreSQL did not start. See .local\logs\postgres.log."
        }
    }
    Write-Ok "PostgreSQL is running on port $port"
}

function Test-Redis {
    $settings = Get-RootSettings
    $port = [int]$settings['REDIS_PORT']
    if (-not (Test-Port $port)) { Stop-WithError "Redis is not reachable on port $port. Start the Redis service, then try again." }
    Write-Ok "Redis is reachable on port $port"
}

function Get-AppProcess([string]$Name) {
    # The start time guards against a process id that Windows has since given to another program.
    $file = Join-Path $PidDir "$Name.pid"
    if (-not (Test-Path $file)) { return $null }
    $id, $ticks = (Get-Content -LiteralPath $file -Raw).Trim() -split ' '
    $process = Get-Process -Id $id -ErrorAction SilentlyContinue
    if ($process -and "$($process.StartTime.Ticks)" -eq $ticks) { return $process }
    return $null
}
