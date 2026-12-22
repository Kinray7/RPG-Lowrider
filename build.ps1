#requires -Version 5.1
<#
.SYNOPSIS
    Builds the standalone DualPaneUI.exe launcher with PyInstaller.

.DESCRIPTION
    Syncs the canonical plugin from ..\dual-pane\RPGMakerDualPaneUI.js into
    .\payload\, builds a single-file windowed exe, then prepares a small
    release folder (exe + README + plugin source + zip).

.PARAMETER NoZip
    Skip creating the release zip.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\build.ps1
#>
[CmdletBinding()]
param(
    [switch]$NoZip
)

Set-StrictMode -Version 2.0
$ErrorActionPreference = "Stop"

$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$repoRoot = Split-Path -Parent $here
$launcher = Join-Path $here "dualpane_launcher.py"
$readme = Join-Path $here "README.md"
$canonicalPlugin = Join-Path $repoRoot "dual-pane\RPGMakerDualPaneUI.js"
$payloadDir = Join-Path $here "payload"
$payloadPlugin = Join-Path $payloadDir "RPGMakerDualPaneUI.js"
$icon = Join-Path $here "assets\icon.ico"
$dist = Join-Path $here "dist"
$build = Join-Path $here "build"
$tmp = Join-Path $here ".build-tmp"

if (-not (Test-Path -LiteralPath $launcher -PathType Leaf)) {
    throw "Launcher source not found: $launcher"
}
if (-not (Test-Path -LiteralPath $readme -PathType Leaf)) {
    throw "README missing: $readme"
}

New-Item -ItemType Directory -Path $payloadDir, $dist, $build, $tmp -Force | Out-Null
if (Test-Path -LiteralPath $canonicalPlugin -PathType Leaf) {
    Copy-Item -LiteralPath $canonicalPlugin -Destination $payloadPlugin -Force
} elseif (-not (Test-Path -LiteralPath $payloadPlugin -PathType Leaf)) {
    throw "Plugin payload not found: $payloadPlugin (and no canonical copy at $canonicalPlugin)"
}

$launcherText = [System.IO.File]::ReadAllText($launcher, [System.Text.Encoding]::UTF8)
$pluginText = [System.IO.File]::ReadAllText($payloadPlugin, [System.Text.Encoding]::UTF8)
$lm = [regex]::Match($launcherText, 'LAUNCHER_VERSION\s*=\s*"([^"]+)"')
$pm = [regex]::Match($pluginText, 'var VERSION\s*=\s*"([^"]+)"')
$launcherVersion = if ($lm.Success) { $lm.Groups[1].Value } else { "0.0.0" }
$pluginVersion = if ($pm.Success) { $pm.Groups[1].Value } else { "0.0.0" }

if (Get-Command node -ErrorAction SilentlyContinue) {
    & node --check $payloadPlugin
    if ($LASTEXITCODE -ne 0) { throw "Plugin syntax check failed." }
}

# Keep every temp/cache write off C: for this build session.
$env:TEMP = $tmp
$env:TMP = $tmp
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PIP_CACHE_DIR = Join-Path $tmp "pip-cache"
$env:PYINSTALLER_CONFIG_DIR = Join-Path $tmp "pyinstaller"

Write-Host ("Building DualPaneUI launcher v{0} with plugin v{1}" -f $launcherVersion, $pluginVersion)

$pyiArgs = @(
    "-m", "PyInstaller",
    "--noconfirm",
    "--clean",
    "--onefile",
    "--windowed",
    "--name", "DualPaneUI",
    "--distpath", $dist,
    "--workpath", $build,
    "--specpath", $build,
    "--add-data", ($payloadPlugin + ";."),
    "--hidden-import", "tkinter.ttk",
    "--hidden-import", "tkinter.filedialog",
    "--hidden-import", "tkinter.messagebox"
)
if (Test-Path -LiteralPath $icon -PathType Leaf) {
    $pyiArgs += @("--icon", $icon)
}
$pyiArgs += $launcher

& python @pyiArgs
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller build failed with exit code $LASTEXITCODE"
}

$exe = Join-Path $dist "DualPaneUI.exe"
if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) {
    throw "Build did not produce $exe"
}

Copy-Item -LiteralPath $readme -Destination (Join-Path $dist "README.md") -Force
Copy-Item -LiteralPath $payloadPlugin -Destination (Join-Path $dist "RPGMakerDualPaneUI.js") -Force

if (-not $NoZip) {
    $zip = Join-Path $dist ("DualPaneUI-v{0}-win64.zip" -f $launcherVersion)
    if (Test-Path -LiteralPath $zip) {
        Remove-Item -LiteralPath $zip -Force
    }
    Compress-Archive -LiteralPath @(
        $exe,
        (Join-Path $dist "README.md"),
        (Join-Path $dist "RPGMakerDualPaneUI.js")
    ) -DestinationPath $zip -Force
    Write-Host ("Release zip: {0}" -f $zip)
}

Write-Host ("Exe: {0} ({1:N1} MB)" -f $exe, ((Get-Item -LiteralPath $exe).Length / 1MB))
Write-Host ("Bundled plugin: v{0}" -f $pluginVersion)
