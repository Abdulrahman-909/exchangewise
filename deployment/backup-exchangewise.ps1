param(
    [string]$BackupDirectory = (Join-Path $env:LOCALAPPDATA "ExchangeWise\Backups"),

    [string]$PostgresBin = "C:\Program Files\PostgreSQL\18\bin"
)

$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"

$Python = Join-Path $Root ".venv\Scripts\python.exe"
$PgDump = Join-Path $PostgresBin "pg_dump.exe"
$PgRestore = Join-Path $PostgresBin "pg_restore.exe"

foreach ($Executable in @($Python, $PgDump, $PgRestore)) {
    if (-not (Test-Path $Executable -PathType Leaf)) {
        throw "Required executable is missing: $Executable"
    }
}

if (-not [System.IO.Path]::IsPathRooted($BackupDirectory)) {
    throw "The backup directory must be an absolute path."
}

$BackupDirectory = [System.IO.Path]::GetFullPath($BackupDirectory)

if (
    $BackupDirectory.TrimEnd('\') -eq $Root.TrimEnd('\') -or
    $BackupDirectory.StartsWith(
        $Root.TrimEnd('\') + '\',
        [System.StringComparison]::OrdinalIgnoreCase
    )
) {
    throw "Backups must be stored outside the project repository."
}

$PreviousSettings = $env:DJANGO_SETTINGS_MODULE

Push-Location $Backend

try {
    $env:DJANGO_SETTINGS_MODULE = "config.settings.production"

    $DatabaseJson = & $Python -c "import json; from django.conf import settings; db=settings.DATABASES['default']; print(json.dumps({k: db.get(k) for k in ('ENGINE', 'NAME', 'USER', 'HOST', 'PORT')}))"

    if ($LASTEXITCODE -ne 0) {
        throw "Could not read ExchangeWise database configuration."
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
    throw "The database must be hosted locally."
}

if (-not $Database.NAME -or -not $Database.USER) {
    throw "Database configuration is incomplete."
}

New-Item `
    -ItemType Directory `
    -Path $BackupDirectory `
    -Force | Out-Null

$Timestamp = Get-Date -Format "yyyyMMdd-HHmmss-fff"

$Filename = "ExchangeWise-$Timestamp.dump"

$Final = Join-Path $BackupDirectory $Filename
$Temporary = "$Final.partial"

$Checksum = "$Final.sha256"
$TemporaryChecksum = "$Checksum.partial"

if (
    (Test-Path $Final) -or
    (Test-Path $Temporary) -or
    (Test-Path $Checksum) -or
    (Test-Path $TemporaryChecksum)
) {
    throw "Backup destination already exists."
}

Write-Host ""
Write-Host "ExchangeWise Database Backup" -ForegroundColor Cyan
Write-Host "Database: $($Database.NAME)"
Write-Host "Database user: $($Database.USER)"
Write-Host "Destination: $Final"
Write-Host ""
Write-Host "Enter your database password when prompted."

try {
    & $PgDump `
        "--host=$($Database.HOST)" `
        "--port=$($Database.PORT)" `
        "--username=$($Database.USER)" `
        "--dbname=$($Database.NAME)" `
        "--format=custom" `
        "--file=$Temporary" `
        "--password"

    if ($LASTEXITCODE -ne 0) {
        throw "PostgreSQL backup failed."
    }

    if (
        -not (Test-Path $Temporary -PathType Leaf) -or
        (Get-Item $Temporary).Length -eq 0
    ) {
        throw "Backup file is missing or empty."
    }

    Write-Host "Checking backup archive..." -ForegroundColor Yellow

    & $PgRestore --list $Temporary | Out-Null

    if ($LASTEXITCODE -ne 0) {
        throw "Backup archive validation failed."
    }

    $Hash = (Get-FileHash `
        -LiteralPath $Temporary `
        -Algorithm SHA256).Hash

    "$Hash  $Filename" |
        Set-Content -LiteralPath $TemporaryChecksum -Encoding ASCII

    Move-Item -LiteralPath $Temporary -Destination $Final

    Move-Item -LiteralPath $TemporaryChecksum -Destination $Checksum

    Write-Host ""
    Write-Host "Backup completed successfully." -ForegroundColor Green
    Write-Host "Backup: $Final"
    Write-Host "Checksum: $Checksum"
    Write-Host "Size: $((Get-Item $Final).Length) bytes"
    Write-Host "SHA-256: $Hash"
}
finally {
    foreach ($Partial in @($Temporary, $TemporaryChecksum)) {
        if (Test-Path $Partial -PathType Leaf) {
            Remove-Item -LiteralPath $Partial -Force
        }
    }
}
