param(
    [string]$LanAddress,

    [switch]$NoBrowser,

    [switch]$MinimizeServers,

    [switch]$PauseOnFailure
)

$ErrorActionPreference = "Stop"

trap {
    if ($PauseOnFailure) {
        Write-Host $_.Exception.Message -ForegroundColor Red
        Read-Host "Press Enter to close" | Out-Null
    }

    break
}

$ServerWindowStyle = "Normal"

if ($MinimizeServers) {
    $ServerWindowStyle = "Minimized"
}

$WaitressScript = Join-Path $PSScriptRoot "start-exchangewise.ps1"
$CaddyScript = Join-Path $PSScriptRoot "start-caddy.ps1"

$PowerShell = Join-Path $PSHOME "powershell.exe"

foreach ($Required in @($WaitressScript, $CaddyScript, $PowerShell)) {
    if (-not (Test-Path $Required -PathType Leaf)) {
        throw "Required file is missing: $Required"
    }
}

$LanArgument = ""

$ApplicationUrl = "https://127.0.0.1:8443"

if ($LanAddress) {
    . (Join-Path $PSScriptRoot "lan-address.ps1")

    Assert-ExchangeWiseLanAddress -Address $LanAddress

    $LanArgument = " -LanAddress $LanAddress"

    $ApplicationUrl = "https://${LanAddress}:8443"
}

$Occupied = @(
    Get-NetTCPConnection `
        -LocalPort 8080,8443,2019 `
        -State Listen `
        -ErrorAction SilentlyContinue
)

if ($Occupied.Count -gt 0) {

    $Occupied |
        Select-Object LocalAddress, LocalPort, OwningProcess |
        Format-Table

    throw "Required server ports are already occupied. Stop existing servers first."
}

$DatabaseService = Get-Service -Name "postgresql-x64-18"

if ($DatabaseService.Status -ne "Running") {
    throw "PostgreSQL is not running."
}

Write-Host ""
Write-Host "ExchangeWise deployment launcher" -ForegroundColor Cyan

if ($LanAddress) {
    & $CaddyScript -LanAddress $LanAddress -ValidateOnly
}
else {
    & $CaddyScript -ValidateOnly
}

function Wait-ForEndpoint {

    param(
        [string]$Url,

        [System.Diagnostics.Process]$Process,

        [int]$TimeoutSeconds = 90
    )

    $Deadline = (Get-Date).AddSeconds($TimeoutSeconds)

    while ((Get-Date) -lt $Deadline) {

        if ($Process.HasExited) {
            throw "Server process exited before becoming ready."
        }

        try {
            $Response = Invoke-WebRequest `
                -Uri $Url `
                -UseBasicParsing `
                -TimeoutSec 3

            if ($Response.StatusCode -eq 200) {
                return
            }
        }
        catch {
            Start-Sleep -Seconds 2
        }
    }

    throw "Server readiness check failed: $Url. Review the server terminal."
}

Write-Host "Starting Waitress..." -ForegroundColor Yellow

$WaitressProcess = Start-Process `
    -FilePath $PowerShell `
    -ArgumentList "-NoProfile -NoExit -ExecutionPolicy RemoteSigned -File `"$WaitressScript`"$LanArgument" `
    -WindowStyle $ServerWindowStyle `
    -PassThru

Wait-ForEndpoint `
    -Url "http://127.0.0.1:8080/_deployment/health/" `
    -Process $WaitressProcess

Write-Host "Waitress is ready." -ForegroundColor Green

Write-Host "Starting Caddy..." -ForegroundColor Yellow

$CaddyProcess = Start-Process `
    -FilePath $PowerShell `
    -ArgumentList "-NoProfile -NoExit -ExecutionPolicy RemoteSigned -File `"$CaddyScript`"$LanArgument" `
    -WindowStyle $ServerWindowStyle `
    -PassThru

Wait-ForEndpoint `
    -Url "$ApplicationUrl/login" `
    -Process $CaddyProcess

Write-Host ""
Write-Host "ExchangeWise is ready." -ForegroundColor Green
Write-Host "Application URL: $ApplicationUrl"
Write-Host "Both server terminals must remain open."
Write-Host "Stop each server with Ctrl+C."
Write-Host ""

if (-not $NoBrowser) {
    Start-Process "$ApplicationUrl/login"
}
