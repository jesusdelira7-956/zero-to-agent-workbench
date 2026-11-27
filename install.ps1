# ==============================================================================
# Zero-to-Agent Workbench (JesseInTheLab) — Universal Windows Installer
# One-Liner Web Install:
#   irm https://raw.githubusercontent.com/jesusdelira7-956/zero-to-agent-workbench/main/install.ps1 | iex
#
# Support the project: https://buymeacoffee.com/JesseInTheLab
# ==============================================================================

param(
    [string]$InstallDir = "$env:USERPROFILE\ZeroToAgentWorkbench",
    [switch]$NoLaunch,
    [switch]$Local
)

$ErrorActionPreference = 'Stop'

function Write-BrandHeader {
    Write-Host ""
    Write-Host " ==================================================================== " -ForegroundColor Cyan
    Write-Host "   Zero-to-Agent Workbench (v2.0.0) — JesseInTheLab                  " -ForegroundColor White
    Write-Host "   Beginner-to-Builder AI Agent Workshop & Model Testing Lab          " -ForegroundColor Gray
    Write-Host "   Support: https://buymeacoffee.com/JesseInTheLab                    " -ForegroundColor Yellow
    Write-Host " ==================================================================== " -ForegroundColor Cyan
    Write-Host ""
}

function Write-Step([string]$msg) { Write-Host " [*] $msg" -ForegroundColor Cyan }
function Write-Success([string]$msg) { Write-Host " [OK] $msg" -ForegroundColor Green }
function Write-Warn([string]$msg) { Write-Host " [!] $msg" -ForegroundColor Yellow }

Write-BrandHeader

# 1. Resolve target directory (local clone vs web download)
if ($Local -or (Test-Path (Join-Path $PSScriptRoot "launcher.py"))) {
    $TargetDir = $PSScriptRoot
    Write-Success "Installing from local directory: $TargetDir"
} else {
    Write-Step "Downloading Zero-to-Agent Workbench from GitHub..."
    if (-not (Test-Path $InstallDir)) {
        New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null
    }
    $ZipPath = Join-Path $env:TEMP "zero-to-agent-workbench.zip"
    $ExtractRoot = Join-Path $env:TEMP "zero-to-agent-workbench-extract"
    if (Test-Path $ExtractRoot) { Remove-Item $ExtractRoot -Recurse -Force }
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    Invoke-WebRequest -Uri "https://github.com/jesusdelira7-956/zero-to-agent-workbench/archive/refs/heads/main.zip" -OutFile $ZipPath -UseBasicParsing
    Expand-Archive -Path $ZipPath -DestinationPath $ExtractRoot -Force
    $Inner = Get-ChildItem -Path $ExtractRoot -Directory | Select-Object -First 1
    Copy-Item -Path (Join-Path $Inner.FullName "*") -Destination $InstallDir -Recurse -Force
    $TargetDir = $InstallDir
    Write-Success "Downloaded to $TargetDir"
}

# 2. Locate Python 3.10+
Write-Step "Locating Python 3.10+..."
$PythonExe = $null
$VenvPy = Join-Path $TargetDir ".venv\Scripts\python.exe"
$ParentVenvPy = Join-Path (Split-Path -Parent (Split-Path -Parent $TargetDir)) ".venv\Scripts\python.exe"

if (Test-Path $VenvPy) {
    $PythonExe = $VenvPy
} elseif (Test-Path $ParentVenvPy) {
    $PythonExe = $ParentVenvPy
} else {
    $SysPy = Get-Command python -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source
    if ($SysPy) { $PythonExe = $SysPy }
}

if (-not $PythonExe) {
    $HasWinget = Get-Command winget -ErrorAction SilentlyContinue
    if ($HasWinget) {
        Write-Step "Python not found. Installing Python 3.11 via winget..."
        winget install -e --id Python.Python.3.11 --accept-package-agreements --accept-source-agreements
        $MachinePath = [Environment]::GetEnvironmentVariable("Path", "Machine")
        $UserPath = [Environment]::GetEnvironmentVariable("Path", "User")
        $env:Path = "$MachinePath;$UserPath"
        $PythonExe = Get-Command python -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source
    }
}

if (-not $PythonExe) {
    Write-Error "Python 3.10+ is required. Install it from https://www.python.org/downloads/ and re-run Install.cmd."
    exit 1
}
Write-Success "Using Python: $PythonExe"

# 3. Install Desktop Shortcut
Write-Step "Creating Windows Desktop shortcut with JesseInTheLab icon..."
& $PythonExe (Join-Path $TargetDir "create_desktop_shortcut.py") --port 8898
Write-Success "Desktop shortcut installed."

# 4. Run self-tests
Write-Step "Running unit verification suite..."
& $PythonExe -m unittest discover -s (Join-Path $TargetDir "tests") -p "test_*.py"
Write-Success "All verification checks passed."

# 5. Launch Web UI unless -NoLaunch
if (-not $NoLaunch) {
    Write-Step "Launching Zero-to-Agent Workbench at http://127.0.0.1:8898 ..."
    & $PythonExe (Join-Path $TargetDir "launcher.py") --port 8898
}
