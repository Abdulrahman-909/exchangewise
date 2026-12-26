param(
    [string]$LanAddress,

    [switch]$ValidateOnly
)

$ErrorActionPreference = "Stop"

$Caddy = Get-Command caddy.exe -CommandType Application -ErrorAction SilentlyContinue

if (-not $Caddy) {

    $env:Path += ";" + [Environment]::GetEnvironmentVariable("Path", "Machine")
    $env:Path += ";" + [Environment]::GetEnvironmentVariable("Path", "User")

    $Caddy = Get-Command caddy.exe -CommandType Application -ErrorAction Stop
}

$PreviousLanAddress = $env:EXCHANGEWISE_LAN_IP

try {
    if ($LanAddress) {
        . (Join-Path $PSScriptRoot "lan-address.ps1")

        Assert-ExchangeWiseLanAddress -Address $LanAddress

        $env:EXCHANGEWISE_LAN_IP = $LanAddress

        $Config = Join-Path $PSScriptRoot "Caddyfile.lan"
    }
    else {
        $Config = Join-Path $PSScriptRoot "Caddyfile"
    }

    if (-not (Test-Path $Config -PathType Leaf)) {
        throw "Caddy configuration is missing."
    }

    if ($ValidateOnly) {
        & $Caddy.Source validate --config $Config --adapter caddyfile
    }
    else {

        Write-Host "ExchangeWise HTTPS reverse proxy" -ForegroundColor Cyan
        Write-Host "Local URL: https://127.0.0.1:8443"

        if ($LanAddress) {
            Write-Host "LAN URL: https://${LanAddress}:8443"
        }

        Write-Host "Press Ctrl+C to stop."
        Write-Host ""

        & $Caddy.Source run --config $Config --adapter caddyfile
    }

    if ($LASTEXITCODE -ne 0) {
        throw "Caddy exited with code $LASTEXITCODE."
    }
}
finally {
    $env:EXCHANGEWISE_LAN_IP = $PreviousLanAddress
}
