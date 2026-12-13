$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$python = Join-Path $repo '.venv/Scripts/python.exe'
$npm = Get-Command npm.cmd -ErrorAction SilentlyContinue
if (-not (Test-Path -LiteralPath $python)) { throw 'Create the project .venv and install requirements.txt first.' }
if (-not $npm) { throw 'Install Node.js with npm first.' }
if (Get-NetTCPConnection -State Listen -LocalPort 8000 -ErrorAction SilentlyContinue) {
    throw 'Port 8000 is already in use. Stop the other local API before running this command.'
}

Push-Location -LiteralPath $repo
$oldToken = $env:IOT_API_TOKEN
$oldPanel = $env:IOT_SERVE_PANEL
try {
    $decision = Get-Content -LiteralPath 'reports/calibration-v1-decision.json' -Raw | ConvertFrom-Json
    if (-not (Test-Path -LiteralPath $decision.model_path -PathType Leaf)) {
        throw 'The saved local model is missing. See models/README.md.'
    }

    & $npm.Source --prefix frontend ci --no-fund
    if ($LASTEXITCODE) { throw 'Frontend dependency installation failed.' }
    & $npm.Source --prefix frontend run build
    if ($LASTEXITCODE) { throw 'Frontend build failed.' }

    if ([string]::IsNullOrWhiteSpace($env:IOT_API_TOKEN)) {
        $tokenFile = Join-Path $repo 'data/interim/local-panel-session.token'
        New-Item -ItemType Directory -Path (Split-Path $tokenFile -Parent) -Force | Out-Null
        if (Test-Path -LiteralPath $tokenFile -PathType Leaf) {
            $env:IOT_API_TOKEN = [IO.File]::ReadAllText($tokenFile).Trim()
        }
        if ([string]::IsNullOrWhiteSpace($env:IOT_API_TOKEN)) {
            $bytes = New-Object byte[] 32
            $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
            try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
            $env:IOT_API_TOKEN = [Convert]::ToBase64String($bytes)
            [IO.File]::WriteAllText($tokenFile, $env:IOT_API_TOKEN)
        }
        Write-Host "API token file: $tokenFile"
    }
    $env:IOT_SERVE_PANEL = '1'
    Write-Host 'Panel: http://127.0.0.1:8000/ (Ctrl+C to stop)'
    & $python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
} finally {
    $env:IOT_API_TOKEN = $oldToken
    $env:IOT_SERVE_PANEL = $oldPanel
    Pop-Location
}
