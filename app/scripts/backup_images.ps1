param(
    [Parameter(Mandatory)][string]$DataDir,
    [Parameter(Mandatory)][string]$UsbRoot
)
$ErrorActionPreference = 'Stop'
$source = (Resolve-Path -LiteralPath (Join-Path $DataDir 'images')).Path
$root = (Resolve-Path -LiteralPath $UsbRoot).Path
$destination = Join-Path $root 'VisureX-images'
if ([IO.Path]::GetPathRoot($source) -eq [IO.Path]::GetPathRoot($destination)) {
    throw 'Use a separate backup drive.'
}
if (!(Test-Path -LiteralPath $destination)) {
    New-Item -ItemType Directory -Path $destination | Out-Null
} elseif ((Get-Item -LiteralPath $destination).Attributes -band [IO.FileAttributes]::ReparsePoint) {
    throw 'The backup destination must be a directory on the backup drive.'
}
$marker = Join-Path $destination '.visurex-image-backup'
if (!(Test-Path -LiteralPath $marker)) {
    if (Get-ChildItem -LiteralPath $destination -Force | Select-Object -First 1) {
        throw 'Choose an empty VisureX-images directory for the first backup.'
    }
    Set-Content -LiteralPath $marker -Value 'VisureX image mirror'
}
$log = Join-Path $root 'VisureX-image-backup.log'
& robocopy $source $destination /MIR /XJ /R:2 /W:2 /XF '.visurex-image-backup' '/NFL' "/LOG+:$log"
if ($LASTEXITCODE -ge 8) { throw "Image backup failed. See $log." }
