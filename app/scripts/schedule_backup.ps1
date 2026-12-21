param(
    [Parameter(Mandatory)][string]$DataDir,
    [Parameter(Mandatory)][string]$UsbRoot,
    [string]$TaskName = 'VisureX nightly backup'
)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$python = Join-Path $repo '.venv-app/Scripts/python.exe'
$data = (Resolve-Path -LiteralPath $DataDir).Path
$usb = (Resolve-Path -LiteralPath $UsbRoot).Path
$images = Join-Path $PSScriptRoot 'backup_images.ps1'
if (!(Test-Path -LiteralPath $python)) { throw 'Install the plant environment first.' }
$backupDir = Join-Path $usb 'VisureX-db'
$quoted = @($data, $python, $backupDir, $images, $usb) | ForEach-Object { $_.Replace("'", "''") }
$payload = @"
`$ErrorActionPreference='Stop'
`$env:VISUREX_DATA_DIR='$($quoted[0])'
& '$($quoted[1])' -m visurex_app backup --to '$($quoted[2])'
if (`$LASTEXITCODE) { exit `$LASTEXITCODE }
& '$($quoted[3])' -DataDir '$($quoted[0])' -UsbRoot '$($quoted[4])'
"@
$encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($payload))
$action = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument "-NoProfile -EncodedCommand $encoded"
$trigger = New-ScheduledTaskTrigger -Daily -At '01:30'
Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Description 'SQLite snapshot and VisureX image mirror'
