param(
    [string]$LanAddress,

    [switch]$AtSignIn
)

$ErrorActionPreference = "Stop"

$Launcher = Join-Path $PSScriptRoot "start-exchangewise-stack.ps1"

if (-not (Test-Path $Launcher -PathType Leaf)) {
    throw "ExchangeWise launcher is missing."
}

$PowerShell = Join-Path $PSHOME "powershell.exe"

$Arguments = "-NoProfile -ExecutionPolicy RemoteSigned -File `"$Launcher`" -MinimizeServers -PauseOnFailure"

if ($LanAddress) {
    . (Join-Path $PSScriptRoot "lan-address.ps1")

    Assert-ExchangeWiseLanAddress -Address $LanAddress

    $Arguments += " -LanAddress $LanAddress"
}

if ($AtSignIn) {

    $Folder = [Environment]::GetFolderPath("Startup")
    $Name = "ExchangeWise Startup.lnk"

    $Arguments += " -NoBrowser"
}
else {
    $Folder = [Environment]::GetFolderPath("DesktopDirectory")
    $Name = "ExchangeWise.lnk"
}

$Destination = Join-Path $Folder $Name

if (Test-Path $Destination) {
    throw "An ExchangeWise shortcut already exists: $Destination"
}

$Shell = New-Object -ComObject WScript.Shell

$Shortcut = $Shell.CreateShortcut($Destination)

$Shortcut.TargetPath = $PowerShell

$Shortcut.Arguments = $Arguments

$Shortcut.WorkingDirectory = $PSScriptRoot

$Shortcut.Description = "Start ExchangeWise"

$Icon = Join-Path $PSScriptRoot "exchangewise.ico"

if (-not (Test-Path $Icon -PathType Leaf)) {
    throw "ExchangeWise icon is missing."
}

$Shortcut.IconLocation = "$Icon,0"

$Shortcut.Save()

Write-Host "Shortcut created successfully." -ForegroundColor Green
Write-Host $Destination
