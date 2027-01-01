# Stops the programs that start.ps1 started. Leaves Redis and any other PostgreSQL server alone.
param([switch]$KeepDatabase)
. "$PSScriptRoot\common.ps1"

Write-Step 'Stopping DevPilot AI'
foreach ($name in 'web', 'worker', 'api') {
    $process = Get-AppProcess $name
    if ($process) {
        # Ends the program with its child processes, such as the reload helper.
        & taskkill.exe /PID $process.Id /T /F | Out-Null
        Write-Ok "Stopped $name"
    }
    Remove-Item -LiteralPath (Join-Path $PidDir "$name.pid") -Force -ErrorAction SilentlyContinue
}
if (-not $KeepDatabase -and (Test-Path (Join-Path $PgData 'postmaster.pid'))) {
    $bin = Get-PgBin
    Invoke-Native 'Stopping PostgreSQL' { & (Join-Path $bin 'pg_ctl.exe') stop -D $PgData -m fast -w | Out-Null }
    Write-Ok 'Stopped the DevPilot database'
}
exit 0
