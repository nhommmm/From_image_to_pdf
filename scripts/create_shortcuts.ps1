param(
    [string]$InstallDir = "$env:LOCALAPPDATA\Programs\FromNhomToPDF",
    [switch]$Remove
)

$ErrorActionPreference = "Stop"

$programsDir = [Environment]::GetFolderPath('Programs')
$desktopDir = [Environment]::GetFolderPath('Desktop')
$shortcutName = "From Nhom To PDF.lnk"

$shortcutPaths = @(
    (Join-Path $programsDir $shortcutName),
    (Join-Path $desktopDir $shortcutName)
)

if ($Remove) {
    foreach ($lnk in $shortcutPaths) {
        if (Test-Path -LiteralPath $lnk) {
            Remove-Item -LiteralPath $lnk -Force
            Write-Output "Removed shortcut: $lnk"
        }
    }
    exit 0
}

$exePath = Join-Path $InstallDir "FromNhomToPDF.exe"
if (-not (Test-Path -LiteralPath $exePath)) {
    Write-Error "Executable not found: $exePath"
    exit 1
}

$shell = New-Object -ComObject WScript.Shell
foreach ($lnk in $shortcutPaths) {
    $parent = Split-Path -Parent $lnk
    if (-not (Test-Path -LiteralPath $parent)) {
        New-Item -ItemType Directory -Path $parent -Force | Out-Null
    }
    $shortcut = $shell.CreateShortcut($lnk)
    $shortcut.TargetPath = $exePath
    $shortcut.WorkingDirectory = $InstallDir
    $shortcut.IconLocation = "$exePath,0"
    $shortcut.Description = "From Nhom To PDF - Offline Image & PDF Converter"
    $shortcut.Save()
    Write-Output "Created shortcut: $lnk -> $exePath"
}
