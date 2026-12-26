param(
    [ValidateRange(1024, 65535)]
    [int]$Port = 8080,

    [ValidateRange(1, 32)]
    [int]$Threads = 8,

    [string]$LanAddress
)

$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot

if ($LanAddress) {
    . (Join-Path $PSScriptRoot "lan-address.ps1")
    Assert-ExchangeWiseLanAddress -Address $LanAddress
}

$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"

$Python = Join-Path $Root ".venv\Scripts\python.exe"
$Waitress = Join-Path $Root ".venv\Scripts\waitress-serve.exe"

$FrontendIndex = Join-Path $Frontend "dist\index.html"
$StaticAssets = Join-Path $Backend "staticfiles\frontend\assets"

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "        ExchangeWise Server" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

if (-not (Test-Path $Python -PathType Leaf)) {
    throw "Python virtual environment is missing."
}

if (-not (Test-Path $Waitress -PathType Leaf)) {
    throw "Waitress is not installed."
}

if (-not (Test-Path $FrontendIndex -PathType Leaf)) {
    throw "Production frontend build is missing."
}

if (-not (Test-Path $StaticAssets -PathType Container)) {
    throw "Production static files are missing. Run collectstatic first."
}

$PreviousSettings = $env:DJANGO_SETTINGS_MODULE
$PreviousAllowedHosts = $env:DJANGO_ALLOWED_HOSTS

Push-Location $Backend

try {
    $env:DJANGO_SETTINGS_MODULE = "config.settings.production"

    if ($LanAddress) {
        $env:DJANGO_ALLOWED_HOSTS = "localhost,127.0.0.1,$LanAddress"
    }

    Write-Host "Checking Django configuration..." -ForegroundColor Yellow

    & $Python manage.py check

    if ($LASTEXITCODE -ne 0) {
        throw "Django configuration check failed."
    }

    Write-Host "Checking database migrations..." -ForegroundColor Yellow

    & $Python manage.py migrate --check

    if ($LASTEXITCODE -ne 0) {
        throw "Database connection or migration check failed."
    }

    Write-Host ""
    Write-Host "Startup checks completed." -ForegroundColor Green
    Write-Host ""
    Write-Host "Address: http://127.0.0.1:$Port"
    Write-Host "Worker threads: $Threads"
    Write-Host "Settings: Production"
    Write-Host "Network access: Loopback only"
    Write-Host ""
    Write-Host "Local HTTP verification only. Do not enter credentials."
    Write-Host "Press Ctrl+C to stop the server."
    Write-Host ""

    & $Waitress `
        "--listen=127.0.0.1:$Port" `
        "--threads=$Threads" `
        "--trusted-proxy=127.0.0.1" `
        "--trusted-proxy-count=1" `
        "--trusted-proxy-headers=x-forwarded-for x-forwarded-proto" `
        "config.wsgi:application"

    if ($LASTEXITCODE -ne 0) {
        throw "Waitress exited with code $LASTEXITCODE."
    }
}
finally {
    $env:DJANGO_SETTINGS_MODULE = $PreviousSettings
    $env:DJANGO_ALLOWED_HOSTS = $PreviousAllowedHosts

    Pop-Location
}
