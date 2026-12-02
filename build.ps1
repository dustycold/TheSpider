<#
.SYNOPSIS
    CyberSpider - restructure sources, run tests, build and package a Windows installer.

.DESCRIPTION
    Steps:
      1) Flatten the deeply nested tree
             spider-V7.0\spider-V7.0\spider-V4.0\spider\spider\
         into <root>\src\ (modules + spiders package side by side).
      2) Remove redundant artifacts: empty venv stub, __pycache__, logs,
         empty build/dist/packaging/tests dirs, stale output, duplicate .spec,
         .idea and the legacy nested tree.
      3) Detect Python, install runtime deps from requirements.txt and PyInstaller.
      4) Run the unittest regression suite (abort packaging on failure).
      5) Build with PyInstaller using CyberSpider.spec -> dist\CyberSpider\.
      6) Package: Inno Setup 6 -> dist\installer\CyberSpider-Setup-<ver>.exe,
         otherwise fall back to dist\CyberSpider-<ver>-portable.zip.

    The script is idempotent: existing source files are never overwritten and the
    legacy tree is deleted only after a successful build.

.NOTES
    This file is intentionally ASCII-only. Windows PowerShell 5.1 decodes
    BOM-less script files using the system ANSI code page, so non-ASCII text
    would break parsing.

.EXAMPLE
    .\build.ps1

.EXAMPLE
    .\build.ps1 -Version 1.1.0 -SkipTests -KeepLegacy
#>
[CmdletBinding()]
param(
    [string]$Version = '1.0.0',
    [switch]$KeepLegacy,
    [switch]$SkipTests
)

$ErrorActionPreference = 'Stop'

$Root       = $PSScriptRoot
$SrcDir     = Join-Path $Root 'src'
$SpidersDir = Join-Path $SrcDir 'spiders'
$DistDir    = Join-Path $Root 'dist'
$BuildDir   = Join-Path $Root 'build'
$DocsDir    = Join-Path $Root 'docs'
$TestsDir   = Join-Path $Root 'tests'
$ManualDir  = Join-Path $TestsDir 'manual'
$SpecFile   = Join-Path $Root 'CyberSpider.spec'
$ReqFile    = Join-Path $Root 'requirements.txt'
$IssFile    = Join-Path $Root 'installer\CyberSpider.iss'

$LegacyRoot = Join-Path $Root 'spider-V7.0'
$LegacyPkg  = Join-Path $LegacyRoot 'spider-V7.0\spider-V4.0\spider'
$LegacyCode = Join-Path $LegacyPkg 'spider'

function Write-Step($msg) { Write-Host "`n==> $msg" -ForegroundColor Cyan }
function Write-Ok($msg)   { Write-Host "    [OK]   $msg" -ForegroundColor Green }
function Write-Note($msg) { Write-Host "    [INFO] $msg" -ForegroundColor Yellow }

function Copy-IfMissing {
    param([string]$Source, [string]$TargetDir)
    if (-not (Test-Path -LiteralPath $Source)) { return }
    $target = Join-Path $TargetDir (Split-Path -Leaf $Source)
    if (Test-Path -LiteralPath $target) { return }
    Copy-Item -LiteralPath $Source -Destination $target
}

# ---------------------------------------------------------------------------
# 1. Restructure
# ---------------------------------------------------------------------------
Write-Step '1/6 Restructuring directories'

foreach ($d in @($SrcDir, $SpidersDir, $DocsDir, $TestsDir, $ManualDir, (Join-Path $Root 'installer'))) {
    if (-not (Test-Path -LiteralPath $d)) {
        New-Item -ItemType Directory -Path $d -Force | Out-Null
    }
}

if (Test-Path -LiteralPath $LegacyCode) {
    $modules = @(
        'gui.py', 'main.py', 'config.py', 'utils.py',
        'storage.py', 'spider_base.py', 'image_downloader.py', 'exceptions.py'
    )
    foreach ($m in $modules) {
        Copy-IfMissing (Join-Path $LegacyCode $m) $SrcDir
    }

    Get-ChildItem -LiteralPath (Join-Path $LegacyCode 'spiders') -Filter '*.py' -File -ErrorAction SilentlyContinue |
        ForEach-Object { Copy-IfMissing $_.FullName $SpidersDir }

    Copy-IfMissing (Join-Path $LegacyPkg 'cyber_gui.html') $DocsDir
    # Manual scratch scripts go to tests\manual\ and are renamed so that
    # unittest discovery (which also scans namespace packages) never imports them.
    $scratch = @{
        'simple_test.py'    = 'manual_simple_test.py'
        'test_cyber_gui.py' = 'manual_gui_smoke.py'
    }
    foreach ($name in $scratch.Keys) {
        $srcFile = Join-Path $LegacyPkg $name
        $dstFile = Join-Path $ManualDir $scratch[$name]
        if ((Test-Path -LiteralPath $srcFile) -and -not (Test-Path -LiteralPath $dstFile)) {
            Copy-Item -LiteralPath $srcFile -Destination $dstFile
        }
    }

    $mockup = Join-Path $DocsDir 'cyber_gui.html'
    if (Test-Path -LiteralPath $mockup) {
        Move-Item -LiteralPath $mockup -Destination (Join-Path $DocsDir 'gui-mockup.html') -Force
        Write-Ok 'GUI mockup -> docs\gui-mockup.html'
    }
    Write-Ok 'Sources collected into src\'
} else {
    Write-Note 'Legacy tree not found, using existing src\ as is'
}

# Verify sources before touching anything destructive
$required = @('gui.py', 'config.py', 'storage.py', 'spider_base.py', 'utils.py', 'exceptions.py')
$missing = @()
foreach ($f in $required) {
    if (-not (Test-Path -LiteralPath (Join-Path $SrcDir $f))) { $missing += $f }
}
if (-not (Test-Path -LiteralPath (Join-Path $SpidersDir 'generic_spider.py'))) {
    $missing += 'spiders\generic_spider.py'
}
if ($missing.Count -gt 0) {
    throw ("Source tree incomplete, missing: " + ($missing -join ', ') + ". Aborted, nothing was deleted.")
}
Write-Ok ("Source check passed ({0} modules + spiders package)" -f $required.Count)

# ---------------------------------------------------------------------------
# 2. Python environment
# ---------------------------------------------------------------------------
Write-Step '2/6 Detecting Python'

function Resolve-Python {
    $candidates = New-Object System.Collections.Generic.List[string]
    $candidates.Add((Join-Path $Root '.venv\Scripts\python.exe'))
    foreach ($name in @('python', 'py')) {
        $cmd = Get-Command $name -ErrorAction SilentlyContinue
        if ($cmd -and $cmd.Source) { $candidates.Add($cmd.Source) }
    }
    foreach ($exe in $candidates) {
        if (-not (Test-Path -LiteralPath $exe)) { continue }
        try {
            $ver = & $exe -c "import sys;print('%d.%d' % sys.version_info[:2])" 2>$null
        } catch {
            continue
        }
        if ($LASTEXITCODE -eq 0 -and $ver) {
            return @{ Exe = $exe; Version = ($ver | Select-Object -First 1) }
        }
    }
    return $null
}

$python = Resolve-Python
if (-not $python) {
    throw 'No usable Python found. Install Python 3.10+ and enable "Add python.exe to PATH".'
}
Write-Ok ("Python {0} at {1}" -f $python.Version, $python.Exe)

# Windows PowerShell 5.1 turns ANY native stderr output into a terminating
# NativeCommandError while $ErrorActionPreference is 'Stop'. Tools like python
# and unittest routinely write to stderr, so every native call goes through
# Invoke-Native, which relaxes the preference and returns the real exit code.
function Invoke-Native {
    param([string]$Exe, [string[]]$Arguments)
    $previous = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        # Render stderr as plain text so it is not shown as a NativeCommandError block
        & $Exe $Arguments 2>&1 | ForEach-Object { Write-Host $_ }
        $code = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $previous
    }
    return $code
}

function Test-Module {
    param([string]$Module)
    $previous = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    & $python.Exe -c "import $Module" 2>&1 | Out-Null
    $ok = ($LASTEXITCODE -eq 0)
    $ErrorActionPreference = $previous
    return $ok
}

$needInstall = $false
foreach ($mod in @('requests', 'bs4', 'pandas', 'yaml', 'openpyxl')) {
    if (-not (Test-Module $mod)) {
        $needInstall = $true
        Write-Note ("Missing module: {0}" -f $mod)
    }
}
if ($needInstall) {
    Write-Note 'Installing requirements.txt ...'
    $rc = Invoke-Native $python.Exe @('-m', 'pip', 'install', '--disable-pip-version-check', '-r', $ReqFile)
    if ($rc -ne 0) { throw 'Dependency installation failed. Check network / pip index settings.' }
    Write-Ok 'Dependencies installed'
} else {
    Write-Ok 'Runtime dependencies already present'
}

if (-not (Test-Module 'PyInstaller')) {
    Write-Note 'Installing PyInstaller ...'
    $rc = Invoke-Native $python.Exe @('-m', 'pip', 'install', '--disable-pip-version-check', 'pyinstaller')
    if ($rc -ne 0) { throw 'PyInstaller installation failed.' }
}
Write-Ok 'PyInstaller ready'

# ---------------------------------------------------------------------------
# 3. Unit and regression tests
# ---------------------------------------------------------------------------
Write-Step '3/6 Running unit and regression tests'

if ($SkipTests) {
    Write-Note 'Skipped because -SkipTests was given'
} else {
    $rc = Invoke-Native $python.Exe @('-m', 'unittest', 'discover', '-s', $TestsDir, '-v')
    if ($rc -ne 0) {
        throw 'Tests failed, packaging aborted. Fix the failures or re-run with -SkipTests.'
    }
    Write-Ok 'All tests passed'
}

# ---------------------------------------------------------------------------
# 4. PyInstaller build
# ---------------------------------------------------------------------------
Write-Step '4/6 Building application'

if (Test-Path -LiteralPath $DistDir)  { Remove-Item -LiteralPath $DistDir  -Recurse -Force }
if (Test-Path -LiteralPath $BuildDir) { Remove-Item -LiteralPath $BuildDir -Recurse -Force }

$rc = Invoke-Native $python.Exe @('-m', 'PyInstaller', '--noconfirm', '--clean', '--distpath', $DistDir, '--workpath', $BuildDir, $SpecFile)
if ($rc -ne 0) { throw 'PyInstaller build failed. See the output above.' }

$exePath = Join-Path $DistDir 'CyberSpider\CyberSpider.exe'
if (-not (Test-Path -LiteralPath $exePath)) {
    throw ("Build artifact missing: " + $exePath)
}
Write-Ok ("Created " + $exePath)

# ---------------------------------------------------------------------------
# 5. Installer package
# ---------------------------------------------------------------------------
Write-Step '5/6 Creating installer package'

$isccCandidates = @(
    (Join-Path $env:ProgramFiles 'Inno Setup 6\ISCC.exe'),
    (Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe'),
    (Join-Path $env:LOCALAPPDATA 'Programs\Inno Setup 6\ISCC.exe')
)
$iscc = $null
foreach ($c in $isccCandidates) {
    if ($c -and (Test-Path -LiteralPath $c)) { $iscc = $c; break }
}

if ($iscc -and (Test-Path -LiteralPath $IssFile)) {
    $rc = Invoke-Native $iscc @("/DMyAppVersion=$Version", $IssFile)
    if ($rc -ne 0) { throw 'Inno Setup compilation failed.' }
    $setup = Join-Path $DistDir "installer\CyberSpider-Setup-$Version.exe"
    if (-not (Test-Path -LiteralPath $setup)) { throw ("Installer not found: " + $setup) }
    Write-Ok ("Installer: " + $setup)
} else {
    Write-Note 'Inno Setup 6 not found, falling back to a portable zip.'
    Write-Note 'Install Inno Setup 6 and re-run to get a .exe installer.'
    $zip = Join-Path $DistDir "CyberSpider-$Version-portable.zip"
    if (Test-Path -LiteralPath $zip) { Remove-Item -LiteralPath $zip -Force }
    Compress-Archive -Path (Join-Path $DistDir 'CyberSpider\*') -DestinationPath $zip -CompressionLevel Optimal
    Write-Ok ("Portable package: " + $zip)
}

# ---------------------------------------------------------------------------
# 6. Cleanup
# ---------------------------------------------------------------------------
Write-Step '6/6 Cleaning redundant directories'

$legacyGone = $false
if ($KeepLegacy) {
    Write-Note 'Legacy tree kept because -KeepLegacy was given'
} elseif (Test-Path -LiteralPath $LegacyRoot) {
    Remove-Item -LiteralPath $LegacyRoot -Recurse -Force
    $legacyGone = $true
    Write-Ok 'Removed spider-V7.0 (venv stub, __pycache__, logs, empty build/dist, duplicate spec, .idea)'
} else {
    Write-Ok 'Legacy tree already absent'
}

if (Test-Path -LiteralPath $BuildDir) {
    Remove-Item -LiteralPath $BuildDir -Recurse -Force
}
Get-ChildItem -LiteralPath $SrcDir -Recurse -Directory -Filter '__pycache__' -ErrorAction SilentlyContinue |
    Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
Get-ChildItem -LiteralPath $Root -Filter '*.log' -File -ErrorAction SilentlyContinue |
    Remove-Item -Force -ErrorAction SilentlyContinue
Get-ChildItem -LiteralPath $SrcDir -Filter '*.log' -File -ErrorAction SilentlyContinue |
    Remove-Item -Force -ErrorAction SilentlyContinue

Write-Host "`nBuild finished." -ForegroundColor Green
Write-Host ("  Sources : " + $SrcDir)
Write-Host ("  Program : " + (Join-Path $DistDir 'CyberSpider'))
Write-Host ("  Output  : " + $DistDir)
if ($legacyGone) {
    Write-Host '  Legacy nested tree removed. Restore from version control if you need to roll back.'
}
