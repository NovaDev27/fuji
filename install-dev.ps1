<#
.SYNOPSIS
    Installs the Fuji Language from source (Windows PowerShell)
.DESCRIPTION
    Checks for Python 3.12+, creates a virtual environment and installs what is needed.
    Use:  .\install-dev.ps1   (for working on the code; to just use Fuji: install.ps1)
#>

$ErrorActionPreference = "Stop"

$FujiDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location -LiteralPath $FujiDir

# -- 1. Find Python 3 --------------------------------------------------------

$Python = ""

foreach ($cmd in @("python", "py")) {
    $ver = & $cmd --version 2>&1
    if ($LASTEXITCODE -eq 0 -and $ver -match "Python 3") {
        $Python = $cmd
        break
    }
}

if (-not $Python) {
    Write-Host "== FUJI ERROR ================================"
    Write-Host "  Python 3 was not found in the PATH."
    Write-Host "  Install Python 3.12+ from:"
    Write-Host "    https://python.org/downloads/"
    Write-Host "=============================================="
    exit 1
}

# -- 2. Check the version (>= 3.12) ------------------------------------------

$RawVer = & $Python --version 2>&1
Write-Host $RawVer

if ($RawVer -match "Python (\d+)\.(\d+)") {
    $Major = [int]$Matches[1]
    $Minor = [int]$Matches[2]

    if ($Major -lt 3 -or ($Major -eq 3 -and $Minor -lt 12)) {
        Write-Host "== FUJI ERROR ================================"
        Write-Host "  Python version: $Major.$Minor"
        Write-Host "  Python 3.12 or newer is needed."
        Write-Host "=============================================="
        exit 1
    }

    Write-Host "  OK Python $Major.$Minor found"
} else {
    Write-Host "== FUJI ERROR ================================"
    Write-Host "  Could not tell the Python version."
    Write-Host "=============================================="
    exit 1
}

# -- 3. Virtual environment --------------------------------------------------

if (Test-Path -LiteralPath ".venv") {
    Write-Host "  ~ The virtual environment .venv already exists, creating it again..."
    Remove-Item -Recurse -Force ".venv"
}

Write-Host "  -> Creating the virtual environment..."
& $Python -m venv .venv

# -- 4. Install what is needed -----------------------------------------------

# Uses the Python inside .venv by its path, so nothing is installed into the
# system Python by mistake (the "py" launcher may point to another one).
$VenvPy   = [System.IO.Path]::Combine($FujiDir, ".venv", "Scripts", "python.exe")
$FujiExe  = [System.IO.Path]::Combine($FujiDir, ".venv", "Scripts", "fuji.exe")

Write-Host "  -> Installing the fuji command..."
& $VenvPy -m pip install --quiet -e .
if ($LASTEXITCODE -ne 0) {
    Write-Host "== FUJI ERROR ================================"
    Write-Host "  Could not install the fuji command."
    Write-Host "  Check your internet and run install-dev.ps1 again."
    Write-Host "=============================================="
    exit 1
}

Write-Host "  -> Installing pytest (for working on Fuji's code)..."
& $VenvPy -m pip install --quiet pytest pytest-cov

# -- 5. Check ----------------------------------------------------------------

$Version = & $FujiExe --version
if ($LASTEXITCODE -ne 0) {
    Write-Host "== FUJI ERROR ================================"
    Write-Host "  The fuji command was installed but did not answer."
    Write-Host "  Report it at https://github.com/NovaDev27/fuji/issues"
    Write-Host "=============================================="
    exit 1
}

# -- 6. Last message ---------------------------------------------------------

Write-Host ""
Write-Host "+----------------------------------------------+"
Write-Host "|   Fuji Language installed!                   |"
Write-Host "+----------------------------------------------+"
Write-Host ""
Write-Host "  $Version"
Write-Host ""
Write-Host "  In each new terminal, turn the environment on first:"
Write-Host "    .\.venv\Scripts\Activate.ps1"
Write-Host ""
Write-Host "  Then just run:"
Write-Host "    fuji tests/examples/hello.fj"
Write-Host ""
Write-Host "  To test the interpreter:"
Write-Host "    python -m pytest tests/ -v"
Write-Host ""
