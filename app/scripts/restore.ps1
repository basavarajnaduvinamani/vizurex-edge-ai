param(
    [Parameter(Mandatory)][string]$DataDir,
    [Parameter(Mandatory)][string]$Snapshot,
    [Parameter(Mandatory)][string]$ServiceName
)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$python = Join-Path $repo '.venv-app/Scripts/python.exe'
$env:VISUREX_DATA_DIR = (Resolve-Path -LiteralPath $DataDir).Path
$file = (Resolve-Path -LiteralPath $Snapshot).Path
if (!(Test-Path -LiteralPath $python)) { throw 'Install the plant environment first.' }
if ((Read-Host "Restore $file to $env:VISUREX_DATA_DIR and restart $ServiceName [y/N]") -ne 'y') { return }
$service = Get-Service -Name $ServiceName
$wasRunning = $service.Status -ne 'Stopped'
if ($wasRunning) { Stop-Service -InputObject $service }
try {
    & $python -m visurex_app restore --from $file --yes
    if ($LASTEXITCODE) { throw 'Restore failed. Read the CLI error above.' }
} finally {
    if ($wasRunning) { Start-Service -InputObject $service }
}
