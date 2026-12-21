param(
    [Parameter(Mandatory)][string]$DataDir,
    [Parameter(Mandatory)][string]$LanIp,
    [int]$Port = 8000
)
$ErrorActionPreference = 'Stop'
if ([string]::IsNullOrWhiteSpace($env:VISUREX_SECRET_KEY)) {
    throw 'Set VISUREX_SECRET_KEY in this process before starting the private LAN service.'
}
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$venv = Join-Path $repo '.venv-app'
$python = Join-Path $venv 'Scripts/python.exe'
if (!(Test-Path -LiteralPath $python)) {
    python -m venv $venv
    if ($LASTEXITCODE) { throw 'Could not create the VisureX environment.' }
}
& $python -m pip install -e (Join-Path $repo 'app')
if ($LASTEXITCODE) { throw 'Could not install VisureX.' }
$env:VISUREX_MODE = 'plant'
$env:VISUREX_DATA_DIR = [IO.Path]::GetFullPath($DataDir)
$env:VISUREX_PUBLIC_HOST = $LanIp
& $python -m visurex_app serve --host '0.0.0.0' --port $Port
exit $LASTEXITCODE
