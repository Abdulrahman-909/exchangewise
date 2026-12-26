function Assert-ExchangeWiseLanAddress {

    param(
        [Parameter(Mandatory = $true)]
        [string]$Address
    )

    $Parsed = $null

    if (-not [System.Net.IPAddress]::TryParse($Address, [ref]$Parsed)) {
        throw "Invalid LAN IP address."
    }

    if ($Parsed.AddressFamily -ne [System.Net.Sockets.AddressFamily]::InterNetwork) {
        throw "An IPv4 LAN address is required."
    }

    if ($Parsed.ToString() -ne $Address) {
        throw "Use the standard IPv4 address format."
    }

    $Bytes = $Parsed.GetAddressBytes()

    $Private = (
        ($Bytes[0] -eq 10) -or
        ($Bytes[0] -eq 172 -and $Bytes[1] -ge 16 -and $Bytes[1] -le 31) -or
        ($Bytes[0] -eq 192 -and $Bytes[1] -eq 168)
    )

    if (-not $Private) {
        throw "Only private LAN IPv4 addresses are supported."
    }

    $Interface = Get-NetIPAddress `
        -IPAddress $Address `
        -AddressFamily IPv4 `
        -ErrorAction Stop |
        Where-Object { $_.AddressState -eq "Preferred" } |
        Select-Object -First 1

    if (-not $Interface) {
        throw "The LAN address is not assigned to this computer."
    }

    $Profile = Get-NetConnectionProfile `
        -InterfaceIndex $Interface.InterfaceIndex `
        -ErrorAction Stop

    if ($Profile.NetworkCategory -ne "Private") {
        throw "LAN deployment requires a trusted Private network profile."
    }

    Write-Host "LAN address validated: $Address" -ForegroundColor Green
}
