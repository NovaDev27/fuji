<#
.SYNOPSIS
    Instalacao da Fuji Language (Windows PowerShell)
.DESCRIPTION
    Verifica Python 3.12+, cria ambiente virtual e instala dependencias.
    Uso:  .\install.ps1
#>

$ErrorActionPreference = "Stop"

$FujiDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location -LiteralPath $FujiDir

# -- 1. Encontrar o Python 3 -------------------------------------------------

$Python = ""

foreach ($cmd in @("python", "py")) {
    $ver = & $cmd --version 2>&1
    if ($LASTEXITCODE -eq 0 -and $ver -match "Python 3") {
        $Python = $cmd
        break
    }
}

if (-not $Python) {
    Write-Host "== ERRO FUJI ================================="
    Write-Host "  Python 3 nao encontrado no PATH."
    Write-Host "  Instale o Python 3.12+ em:"
    Write-Host "    https://python.org/downloads/"
    Write-Host "=============================================="
    exit 1
}

# -- 2. Verificar versao (>= 3.12) -------------------------------------------

$RawVer = & $Python --version 2>&1
Write-Host $RawVer

if ($RawVer -match "Python (\d+)\.(\d+)") {
    $Major = [int]$Matches[1]
    $Minor = [int]$Matches[2]

    if ($Major -lt 3 -or ($Major -eq 3 -and $Minor -lt 12)) {
        Write-Host "== ERRO FUJI ================================="
        Write-Host "  Versao do Python: $Major.$Minor"
        Write-Host "  E necessario Python 3.12 ou superior."
        Write-Host "=============================================="
        exit 1
    }

    Write-Host "  OK Python $Major.$Minor detectado"
} else {
    Write-Host "== ERRO FUJI ================================="
    Write-Host "  Nao foi possivel identificar a versao do Python."
    Write-Host "=============================================="
    exit 1
}

# -- 3. Ambiente virtual -----------------------------------------------------

if (Test-Path -LiteralPath ".venv") {
    Write-Host "  ~ Ambiente virtual .venv ja existe, recriando..."
    Remove-Item -Recurse -Force ".venv"
}

Write-Host "  -> Criando ambiente virtual..."
& $Python -m venv .venv

# -- 4. Ativar e instalar dependencias ---------------------------------------

Write-Host "  -> Ativando ambiente virtual..."
$Activate = [System.IO.Path]::Combine($FujiDir, ".venv", "Scripts", "Activate.ps1")
. $Activate

Write-Host "  -> Instalando dependencias de desenvolvimento..."
& $Python -m pip install --quiet pytest pytest-cov

# -- 5. Mensagem final -------------------------------------------------------

Write-Host ""
Write-Host "+----------------------------------------------+"
Write-Host "|   Fuji Language instalada com sucesso!        |"
Write-Host "+----------------------------------------------+"
Write-Host ""
Write-Host "  Ambiente virtual: .venv"
Write-Host ""
Write-Host "  Para ativar o ambiente:"
Write-Host "    .\.venv\Scripts\Activate.ps1"
Write-Host ""
Write-Host "  Para executar um programa Fuji:"
Write-Host "    python main.py tests/examples/hello.fj"
Write-Host ""
Write-Host "  Para testar tudo:"
Write-Host "    python -m pytest tests/ -v"
Write-Host ""
