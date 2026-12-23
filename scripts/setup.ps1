<#
.SYNOPSIS
  Prepares DevPilot AI for local development on Windows. Safe to run again.
.DESCRIPTION
  Creates missing .env files, installs dependencies, creates a private PostgreSQL server in
  .local\pgdata, applies the migrations and adds the demo account. It never changes an existing
  PostgreSQL installation and never overwrites an existing .env file.
.PARAMETER DatabasePassword
  Password for the devpilot_app database user. Generated when left out.
.PARAMETER DemoPassword
  Password for the local demo account. Generated when left out; read it from backend\.env.
#>
param([string]$DatabasePassword, [string]$DemoPassword, [switch]$SkipInstall)
. "$PSScriptRoot\common.ps1"

Write-Step 'Checking required tools'
foreach ($tool in 'python', 'node', 'npm') {
    if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) { Stop-WithError "$tool is not installed or not on PATH." }
}
$pgBin = Get-PgBin
Write-Ok "Python, Node.js and PostgreSQL programs found"

Write-Step 'Checking environment files'
New-Item -ItemType Directory -Force $LocalDir, $LogDir, $PidDir | Out-Null
$rootEnv = Join-Path $Root '.env'
if (-not (Test-Path $rootEnv)) {
    if (-not $DatabasePassword) { $DatabasePassword = New-Secret 16 }
    if ($DatabasePassword.Contains("'")) { Stop-WithError 'The database password cannot contain a single quote.' }
    $text = [IO.File]::ReadAllText("$rootEnv.example")
    $text = $text.Replace('POSTGRES_ADMIN_PASSWORD=', "POSTGRES_ADMIN_PASSWORD=$(New-Secret 24)")
    $text = $text.Replace('POSTGRES_APP_PASSWORD=', "POSTGRES_APP_PASSWORD='$DatabasePassword'")
    Write-Utf8 $rootEnv $text
    Write-Ok 'Created .env'
} else { Write-Ok '.env already exists, left unchanged' }
$settings = Get-RootSettings

$backendEnv = Join-Path $BackendDir '.env'
if (-not (Test-Path $backendEnv)) {
    if (-not $DemoPassword) { $DemoPassword = New-Secret 10 }
    $encoded = [Uri]::EscapeDataString($settings['POSTGRES_APP_PASSWORD'])
    $url = "postgresql+asyncpg://$($settings['POSTGRES_APP_USER']):$encoded@localhost:$($settings['POSTGRES_PORT'])/$($settings['POSTGRES_DB'])"
    $text = [IO.File]::ReadAllText("$backendEnv.example")
    $text = [regex]::Replace($text, '(?m)^DATABASE_URL=.*$', { "DATABASE_URL=$url" })
    $text = [regex]::Replace($text, '(?m)^SECRET_KEY=.*$', { "SECRET_KEY=$(New-Secret 48)" })
    $text = [regex]::Replace($text, '(?m)^DEMO_USER_PASSWORD=.*$', { "DEMO_USER_PASSWORD='$DemoPassword'" })
    $text = [regex]::Replace($text, '(?m)^FRONTEND_URL=.*$', { "FRONTEND_URL=http://localhost:$($settings['FRONTEND_PORT'])" })
    Write-Utf8 $backendEnv $text
    Write-Ok 'Created backend\.env'
} else { Write-Ok 'backend\.env already exists, left unchanged' }

$frontendEnv = Join-Path $FrontendDir '.env.local'
if (-not (Test-Path $frontendEnv)) {
    $text = [IO.File]::ReadAllText((Join-Path $FrontendDir '.env.example'))
    $text = [regex]::Replace($text, '(?m)^BACKEND_URL=.*$', { "BACKEND_URL=http://127.0.0.1:$($settings['BACKEND_PORT'])" })
    Write-Utf8 $frontendEnv $text
    Write-Ok 'Created frontend\.env.local'
} else { Write-Ok 'frontend\.env.local already exists, left unchanged' }

if (-not $SkipInstall) {
    Write-Step 'Installing backend dependencies'
    if (-not (Test-Path $VenvPython)) { Invoke-Native 'Creating the Python environment' { python -m venv (Join-Path $BackendDir '.venv') } }
    Invoke-Native 'Installing Python packages' { & $VenvPython -m pip install --quiet --disable-pip-version-check -r (Join-Path $BackendDir 'requirements\dev.txt') }
    Write-Ok 'Backend dependencies installed'
    Write-Step 'Installing frontend dependencies'
    Push-Location $FrontendDir
    try { Invoke-Native 'npm ci' { npm ci --no-fund --no-audit } } finally { Pop-Location }
    Write-Ok 'Frontend dependencies installed'
}

Write-Step 'Preparing PostgreSQL'
$env:PGPASSWORD = $settings['POSTGRES_ADMIN_PASSWORD']
if (-not (Test-Path (Join-Path $PgData 'PG_VERSION'))) {
    $passwordFile = Join-Path $LocalDir 'pw.tmp'
    Write-Utf8 $passwordFile $settings['POSTGRES_ADMIN_PASSWORD']
    try {
        Invoke-Native 'Creating the database server' {
            & (Join-Path $pgBin 'initdb.exe') -D $PgData -U $settings['POSTGRES_ADMIN_USER'] --pwfile=$passwordFile --auth=scram-sha-256 --encoding=UTF8 --locale=C | Out-Null
        }
    } finally { Remove-Item -LiteralPath $passwordFile -Force -ErrorAction SilentlyContinue }
    Write-Ok 'Created a private PostgreSQL server in .local\pgdata'
}
Start-Database
$env:POSTGRES_APP_USER = $settings['POSTGRES_APP_USER']
$env:POSTGRES_APP_PASSWORD = $settings['POSTGRES_APP_PASSWORD']
$env:POSTGRES_DB = $settings['POSTGRES_DB']
Invoke-Native 'Creating the application database' {
    & (Join-Path $pgBin 'psql.exe') -X -q -h localhost -p $settings['POSTGRES_PORT'] -U $settings['POSTGRES_ADMIN_USER'] -d postgres -f (Join-Path $Root 'infrastructure\database\init.sql')
}
Remove-Item Env:PGPASSWORD, Env:POSTGRES_APP_PASSWORD -ErrorAction SilentlyContinue
Write-Ok 'Application database and least-privilege user are ready'
Test-Redis

& "$PSScriptRoot\migrate.ps1"
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& "$PSScriptRoot\seed.ps1"
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Step 'Setup complete. Run scripts\start.ps1 to start the application.'
exit 0
