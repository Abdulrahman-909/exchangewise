param(
    [Parameter(Mandatory = $true)]
    [string]$BackupFile,

    [string]$PostgresBin = "C:\Program Files\PostgreSQL\18\bin",

    [string]$AdminUser = "postgres"
)

$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"

$Python = Join-Path $Root ".venv\Scripts\python.exe"
$CreateDb = Join-Path $PostgresBin "createdb.exe"
$PgRestore = Join-Path $PostgresBin "pg_restore.exe"

foreach ($Executable in @($Python, $CreateDb, $PgRestore)) {
    if (-not (Test-Path $Executable -PathType Leaf)) {
        throw "Required executable is missing: $Executable"
    }
}

$BackupFile = (Resolve-Path -LiteralPath $BackupFile).Path

if ([System.IO.Path]::GetExtension($BackupFile) -ne ".dump") {
    throw "A PostgreSQL dump file is required."
}

$ChecksumFile = "$BackupFile.sha256"

if (-not (Test-Path $ChecksumFile -PathType Leaf)) {
    throw "Backup checksum file is missing."
}

$Manifest = (Get-Content -LiteralPath $ChecksumFile -Raw).Trim()

if ($Manifest -match '^([A-Fa-f0-9]{64})  (.+)$') {
    $ExpectedHash = $Matches[1]
    $ExpectedFilename = $Matches[2]
}
else {
    throw "Invalid checksum file."
}

if ($ExpectedFilename -ne [System.IO.Path]::GetFileName($BackupFile)) {
    throw "Checksum filename does not match the backup."
}

$ActualHash = (Get-FileHash `
    -LiteralPath $BackupFile `
    -Algorithm SHA256).Hash

if ($ExpectedHash -ne $ActualHash) {
    throw "Backup checksum verification failed."
}

Write-Host "Backup checksum verified." -ForegroundColor Green

& $PgRestore --list $BackupFile | Out-Null

if ($LASTEXITCODE -ne 0) {
    throw "Invalid PostgreSQL backup archive."
}

$PreviousSettings = $env:DJANGO_SETTINGS_MODULE

Push-Location $Backend

try {
    $env:DJANGO_SETTINGS_MODULE = "config.settings.production"

    $DatabaseJson = & $Python -c "import json; from django.conf import settings; db=settings.DATABASES['default']; print(json.dumps({k: db.get(k) for k in ('ENGINE', 'NAME', 'USER', 'HOST', 'PORT')}))"

    if ($LASTEXITCODE -ne 0) {
        throw "Could not read database configuration."
    }

    $Database = $DatabaseJson | ConvertFrom-Json
}
finally {
    $env:DJANGO_SETTINGS_MODULE = $PreviousSettings
    Pop-Location
}

if ($Database.ENGINE -ne "django.db.backends.postgresql") {
    throw "PostgreSQL is required."
}

if ($Database.HOST -notin @("localhost", "127.0.0.1", "::1")) {
    throw "Recovery requires a local PostgreSQL server."
}

if (-not $Database.NAME -or -not $Database.USER) {
    throw "Database configuration is incomplete."
}

$Target = "exchangewise_restore_$(Get-Date -Format 'yyyyMMddHHmmssfff')"

if ($Target -eq $Database.NAME) {
    throw "Restoration into the original database is prohibited."
}

Write-Host ""
Write-Host "ExchangeWise Recovery Test" -ForegroundColor Cyan
Write-Host "Original database: $($Database.NAME)"
Write-Host "Recovery database: $Target"
Write-Host ""
Write-Host "Enter the PostgreSQL administrator password."

& $CreateDb `
    "--host=$($Database.HOST)" `
    "--port=$($Database.PORT)" `
    "--username=$AdminUser" `
    "--owner=$($Database.USER)" `
    "--template=template0" `
    "--password" `
    $Target

if ($LASTEXITCODE -ne 0) {
    throw "Could not create the recovery database."
}

Write-Host ""
Write-Host "Enter the ExchangeWise database user password."

& $PgRestore `
    "--host=$($Database.HOST)" `
    "--port=$($Database.PORT)" `
    "--username=$($Database.USER)" `
    "--dbname=$Target" `
    "--no-owner" `
    "--no-privileges" `
    "--single-transaction" `
    "--exit-on-error" `
    "--password" `
    $BackupFile

if ($LASTEXITCODE -ne 0) {
    throw "Restore failed. The original database was not modified. Recovery database: $Target"
}

Write-Host ""
Write-Host "Recovery test restored successfully." -ForegroundColor Green
Write-Host "Original database: $($Database.NAME)"
Write-Host "Recovery database: $Target"
Write-Host "Original database preserved."
