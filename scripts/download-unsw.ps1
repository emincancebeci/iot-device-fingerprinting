[CmdletBinding()]
param(
    [string[]]$Dates = @('16-09-23'),
    [switch]$IncludeDeviceList,
    [switch]$ListOnly
)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$manifestPath = Join-Path $projectRoot 'data/metadata/unsw-downloads.json'
$manifest = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json

if ($ListOnly) {
    $manifest.files | Select-Object id, filename, expected_bytes, url | Format-List
    Write-Output ('Device list: ' + $manifest.device_list_url)
    return
}

# Validate every requested identifier before starting network or file writes.
$requestedDates = @($Dates | Select-Object -Unique)
foreach ($captureId in $requestedDates) {
    if (@($manifest.files | Where-Object { $_.id -eq $captureId }).Count -ne 1) {
        throw "Unknown capture ID: $captureId. Use -ListOnly to see available files."
    }
}

$rawDirectory = Join-Path $projectRoot 'data/raw'
$metadataDirectory = Join-Path $projectRoot 'data/metadata'
$receiptDirectory = Join-Path $metadataDirectory 'downloads'
New-Item -ItemType Directory -Path $rawDirectory, $receiptDirectory -Force | Out-Null

foreach ($captureId in $requestedDates) {
    $capture = $manifest.files | Where-Object { $_.id -eq $captureId }
    $targetPath = Join-Path $rawDirectory $capture.filename
    $partialPath = $targetPath + '.part'

    if (Test-Path -LiteralPath $targetPath) {
        if ((Get-Item -LiteralPath $targetPath).Length -ne [long]$capture.expected_bytes) {
            throw "Existing file has an unexpected size: $targetPath. Inspect it manually before retrying."
        }
        Write-Output ('Using existing archive: ' + $targetPath)
    }
    else {
        if (Test-Path -LiteralPath $partialPath) {
            throw "Partial download already exists: $partialPath. Inspect or remove it manually before retrying."
        }
        Write-Output ('Downloading: ' + $capture.url)
        Invoke-WebRequest -Uri $capture.url -OutFile $partialPath -UseBasicParsing
        if ((Get-Item -LiteralPath $partialPath).Length -ne [long]$capture.expected_bytes) {
            throw "Download size mismatch: $partialPath. The incomplete file was retained for inspection."
        }
        Move-Item -LiteralPath $partialPath -Destination $targetPath
    }

    $receipt = [ordered]@{
        capture_id = $capture.id
        source_url = $capture.url
        verified_at_utc = [DateTime]::UtcNow.ToString('o')
        bytes = (Get-Item -LiteralPath $targetPath).Length
        local_sha256 = (Get-FileHash -LiteralPath $targetPath -Algorithm SHA256).Hash.ToLowerInvariant()
        provider_checksum_verified = $false
    }
    $receiptPath = Join-Path $receiptDirectory ($capture.id + '.json')
    $receipt | ConvertTo-Json | Set-Content -LiteralPath $receiptPath -Encoding UTF8
    Write-Output ('Archive ready: ' + $targetPath)
}

if ($IncludeDeviceList) {
    $deviceListPath = Join-Path $metadataDirectory 'List_Of_Devices.txt'
    $devicePartialPath = $deviceListPath + '.part'
    if (Test-Path -LiteralPath $deviceListPath) {
        Write-Output ('Using existing device list: ' + $deviceListPath)
    }
    else {
        if (Test-Path -LiteralPath $devicePartialPath) {
            throw "Partial device list already exists: $devicePartialPath. Inspect it before retrying."
        }
        Invoke-WebRequest -Uri $manifest.device_list_url -OutFile $devicePartialPath -UseBasicParsing
        if (-not (Select-String -LiteralPath $devicePartialPath -Pattern 'MAC ADDRESS' -Quiet)) {
            throw 'Unexpected device-list content. The downloaded file was retained for inspection.'
        }
        Move-Item -LiteralPath $devicePartialPath -Destination $deviceListPath
        Write-Output ('Device list ready: ' + $deviceListPath)
    }
}
