<#
.SYNOPSIS
    Instala a Fuji sem precisar de Python (Windows).
.DESCRIPTION
    Baixa o pacote da Fuji da pagina de releases do GitHub, confere o SHA-256,
    extrai em %LOCALAPPDATA%\Programs\Fuji e coloca essa pasta no PATH do
    usuario (sem pedir administrador). Rodar de novo atualiza.

    Uso (uma linha, colada direto no PowerShell):
        irm https://raw.githubusercontent.com/NovaDev27/fuji/master/install.ps1 | iex

    Colado direto (sem "powershell -c" em volta) o script roda na propria
    janela: o "fuji" ja funciona nela, e a politica de execucao padrao
    (Restricted) nao atrapalha, porque nada e rodado como arquivo .ps1.
    A forma "powershell -ExecutionPolicy Bypass -c ..." falhou com erro de
    parse num Windows 11 real (14/12/2026) e saiu do README.

    Opcoes, por variavel de ambiente (antes do comando acima):
        $env:FUJI_VERSAO = "v0.3.0"   instala essa versao (padrao: a ultima estavel;
                                      se ainda nao houver estavel, a pre-release mais nova)
        $env:FUJI_DESTINO = "C:\..."  instala em outra pasta
        $env:FUJI_SEM_PATH = "1"      nao mexe no PATH
        $env:FUJI_DESINSTALAR = "1"   remove a Fuji e tira a pasta do PATH

    Quem mexe no codigo da Fuji (com Python): use o install-dev.ps1.

    O arquivo fica sem acento de proposito: o PowerShell 5 do Windows le
    script sem BOM como ANSI e estragaria as letras acentuadas.
#>

# Tudo fica dentro de uma funcao: com "irm | iex", um "exit" fecharia a janela
# do PowerShell da pessoa. So saimos com codigo de erro quando rodamos como
# arquivo (.\install.ps1), que e o que o CI faz.
function Install-Fuji {
    $ErrorActionPreference = "Stop"
    $ProgressPreference = "SilentlyContinue"   # a barra de progresso deixa o download do PowerShell 5 muito lento
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

    $Repo = "NovaDev27/fuji"

    $Destino = $env:FUJI_DESTINO
    if (-not $Destino) { $Destino = Join-Path $env:LOCALAPPDATA "Programs\Fuji" }
    $Pasta = Join-Path $Destino "fuji"            # o pacote traz a pasta fuji\ com fuji.exe dentro
    $Exe = Join-Path $Pasta "fuji.exe"

    function Write-Erro([string[]]$Linhas) {
        Write-Host ""
        Write-Host "== ERRO FUJI ================================="
        foreach ($l in $Linhas) { Write-Host "  $l" }
        Write-Host "=============================================="
    }

    function Get-PathUsuario {
        # Le do registro sem expandir %VARIAVEIS%, para nao estragar o PATH ao gravar de volta.
        $chave = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey("Environment")
        $valor = $chave.GetValue("Path", "", [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
        $chave.Close()
        return [string]$valor
    }

    function Set-PathUsuario([string]$Valor) {
        $chave = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey("Environment", $true)
        $chave.SetValue("Path", $Valor, [Microsoft.Win32.RegistryValueKind]::ExpandString)
        $chave.Close()
        # Avisa as janelas abertas (Explorer, terminais novos) que o PATH mudou.
        [Environment]::SetEnvironmentVariable("FUJI_AVISO_PATH", "1", "User")
        [Environment]::SetEnvironmentVariable("FUJI_AVISO_PATH", $null, "User")
    }

    function Test-MesmaPasta([string]$A, [string]$B) {
        $x = [Environment]::ExpandEnvironmentVariables($A).TrimEnd("\")
        $y = [Environment]::ExpandEnvironmentVariables($B).TrimEnd("\")
        return $x -ieq $y
    }

    # -- Desinstalar -----------------------------------------------------------

    if ($env:FUJI_DESINSTALAR -eq "1") {
        # So apaga o que a Fuji criou: $Destino pode ser uma pasta da pessoa
        # (FUJI_DESTINO), com outros arquivos dentro.
        if (Test-Path -LiteralPath $Exe) {
            try {
                Remove-Item -Recurse -Force -LiteralPath $Pasta
            } catch {
                Write-Erro @("Nao deu para apagar $Pasta.",
                             "Feche os terminais que estao rodando a Fuji e rode de novo.")
                return $false
            }
        }
        # O que o instalador de dois cliques registrou, se foi ele que instalou aqui.
        $apps = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Fuji"
        $local = (Get-ItemProperty -LiteralPath $apps -ErrorAction SilentlyContinue).InstallLocation
        if ($local -and (Test-MesmaPasta $local $Destino)) {
            Remove-Item -Recurse -Force -LiteralPath $apps
            $tipo = "HKCU:\Software\Classes\Fuji.Programa"
            if (Test-Path -LiteralPath $tipo) { Remove-Item -Recurse -Force -LiteralPath $tipo }
            $fj = "HKCU:\Software\Classes\.fj"
            if ((Get-ItemProperty -LiteralPath $fj -ErrorAction SilentlyContinue).'(default)' -eq "Fuji.Programa") {
                Remove-ItemProperty -LiteralPath $fj -Name "(default)"
            }
            foreach ($arquivo in (Join-Path ([Environment]::GetFolderPath("Programs")) "Fuji.lnk"),
                                 (Join-Path $Destino "desinstalar.exe")) {
                if (Test-Path -LiteralPath $arquivo) { Remove-Item -Force -LiteralPath $arquivo }
            }
        }
        if ((Test-Path -LiteralPath $Destino) -and -not (Get-ChildItem -Force -LiteralPath $Destino)) {
            Remove-Item -Force -LiteralPath $Destino
        }
        if ($env:FUJI_SEM_PATH -ne "1") {
            $partes = @((Get-PathUsuario) -split ";" | Where-Object { $_ -and -not (Test-MesmaPasta $_ $Pasta) })
            Set-PathUsuario ($partes -join ";")
            $env:Path = (@($env:Path -split ";" | Where-Object { $_ -and -not (Test-MesmaPasta $_ $Pasta) })) -join ";"
        }
        Write-Host "Fuji removida de $Destino."
        return $true
    }

    # -- 1. Qual pacote ---------------------------------------------------------

    $arq = $env:PROCESSOR_ARCHITEW6432
    if (-not $arq) { $arq = $env:PROCESSOR_ARCHITECTURE }
    if ($arq -eq "ARM64") {
        Write-Host "  Windows ARM: usando o pacote x64 (o Windows roda ele por emulacao)."
    } elseif ($arq -ne "AMD64") {
        Write-Erro @("Este Windows e de 32 bits ($arq).",
                     "A Fuji pronta so existe para 64 bits. Use a instalacao com Python:",
                     "  https://github.com/$Repo#instala%C3%A7%C3%A3o-com-python-para-desenvolver")
        return $false
    }
    $Sufixo = "-windows-x64.zip"

    # -- 2. Qual versao ---------------------------------------------------------

    $Tag = $env:FUJI_VERSAO
    try {
        if (-not $Tag) {
            # 1o: o endereco /releases/latest do site redireciona para a tag da ultima
            # versao estavel (nao gasta o limite de 60 consultas por hora da API,
            # que uma sala de aula inteira atras do mesmo IP esgotaria).
            try {
                $r = Invoke-WebRequest -UseBasicParsing -Method Head "https://github.com/$Repo/releases/latest"
                if ($r.BaseResponse.ResponseUri) { $final = $r.BaseResponse.ResponseUri.AbsoluteUri }   # PowerShell 5
                else { $final = $r.BaseResponse.RequestMessage.RequestUri.AbsoluteUri }                  # PowerShell 7
                if ($final -match "/releases/tag/([^/?#]+)") { $Tag = [Uri]::UnescapeDataString($Matches[1]) }
            } catch { }
            if (-not $Tag) {
                # Sem versao estavel ainda: pega a release mais nova (pode ser pre-release).
                # 2o: a API, que so lista release ja publicada.
                try {
                    $lista = Invoke-RestMethod -UseBasicParsing "https://api.github.com/repos/$Repo/releases?per_page=10"
                    $Tag = @($lista | Where-Object { -not $_.draft })[0].tag_name
                } catch { }
                if (-not $Tag) {
                    # 3o: a API recusa (403) quem passou de 60 consultas por hora no
                    # mesmo IP, e no Brasil muita gente divide IP com a operadora. O
                    # feed releases.atom do site nao tem esse limite e vem da mais
                    # nova para a mais velha. Ele lista tambem tag que ainda nao virou
                    # release (os minutos em que os pacotes estao sendo montados),
                    # entao so vale a primeira que ja tem o SHA256SUMS.txt publicado.
                    $feed = (Invoke-WebRequest -UseBasicParsing "https://github.com/$Repo/releases.atom").Content
                    $candidatas = [regex]::Matches($feed, '/releases/tag/([^"/?#]+)"') |
                        ForEach-Object { [Uri]::UnescapeDataString($_.Groups[1].Value) } |
                        Select-Object -Unique -First 5
                    foreach ($c in $candidatas) {
                        try {
                            Invoke-WebRequest -UseBasicParsing -Method Head "https://github.com/$Repo/releases/download/$c/SHA256SUMS.txt" | Out-Null
                            $Tag = $c
                            break
                        } catch { }
                    }
                }
                if ($Tag) { Write-Host "  Ainda nao ha versao estavel; instalando a pre-release $Tag." }
            }
        }
    } catch {
        Write-Erro @("Nao deu para falar com o GitHub.", "Confira a internet e rode de novo.",
                     "Detalhe: $($_.Exception.Message)")
        return $false
    }
    if (-not $Tag) {
        Write-Erro @("Nao achei nenhuma versao publicada em https://github.com/$Repo/releases")
        return $false
    }

    $Base = "https://github.com/$Repo/releases/download/$Tag"
    $Temp = Join-Path ([IO.Path]::GetTempPath()) ("fuji-instalar-" + [Guid]::NewGuid().ToString("N"))
    New-Item -ItemType Directory -Path $Temp | Out-Null

    try {
        # -- 3. Baixar e conferir o SHA-256 --------------------------------------

        Write-Host "  -> Baixando a Fuji $Tag..."
        try {
            $somas = (Invoke-WebRequest -UseBasicParsing "$Base/SHA256SUMS.txt").Content
            if ($somas -is [byte[]]) { $somas = [Text.Encoding]::UTF8.GetString($somas) }
        } catch {
            Write-Erro @("Nao achei a versao $Tag (ou ela nao tem SHA256SUMS.txt).",
                         "Versoes publicadas: https://github.com/$Repo/releases")
            return $false
        }
        $linha = @($somas -split "`n" | Where-Object { $_.Trim().EndsWith($Sufixo) })[0]
        if (-not $linha) {
            Write-Erro @("A versao $Tag nao tem pacote para Windows x64.")
            return $false
        }
        $Esperado, $Nome = $linha.Trim() -split "\s+\*?", 2
        $Pacote = Join-Path $Temp $Nome
        try {
            Invoke-WebRequest -UseBasicParsing "$Base/$Nome" -OutFile $Pacote
        } catch {
            Write-Erro @("O download de $Nome falhou.", "Confira a internet e rode de novo.",
                         "Detalhe: $($_.Exception.Message)")
            return $false
        }

        $Obtido = (Get-FileHash -Algorithm SHA256 -LiteralPath $Pacote).Hash
        if ($Obtido -ine $Esperado) {
            Write-Erro @("O arquivo baixado nao bate com o SHA-256 publicado.",
                         "Esperado: $Esperado",
                         "Obtido:   $Obtido",
                         "Nada foi instalado. Tente de novo; se repetir, avise em",
                         "  https://github.com/$Repo/issues")
            return $false
        }
        Write-Host "  OK SHA-256 confere"

        # -- 4. Extrair e trocar a pasta -----------------------------------------

        $Novo = Join-Path $Temp "extraido"
        Expand-Archive -LiteralPath $Pacote -DestinationPath $Novo
        if (-not (Test-Path -LiteralPath (Join-Path $Novo "fuji\fuji.exe"))) {
            Write-Erro @("O pacote $Nome veio sem fuji\fuji.exe.", "Avise em https://github.com/$Repo/issues")
            return $false
        }
        New-Item -ItemType Directory -Force -Path $Destino | Out-Null
        if (Test-Path -LiteralPath $Pasta) {
            try {
                Remove-Item -Recurse -Force -LiteralPath $Pasta
            } catch {
                Write-Erro @("Nao deu para trocar a versao antiga em $Pasta.",
                             "Feche os terminais que estao rodando a Fuji e rode de novo.")
                return $false
            }
        }
        Move-Item -LiteralPath (Join-Path $Novo "fuji") -Destination $Pasta

        # -- 5. PATH ---------------------------------------------------------------

        if ($env:FUJI_SEM_PATH -ne "1") {
            $atual = Get-PathUsuario
            $ja = @($atual -split ";" | Where-Object { $_ -and (Test-MesmaPasta $_ $Pasta) })
            if ($ja.Count -eq 0) {
                if ($atual -and -not $atual.EndsWith(";")) { $atual += ";" }
                Set-PathUsuario ($atual + $Pasta)
                Write-Host "  OK $Pasta colocada no PATH do usuario"
            }
            if (-not (@($env:Path -split ";") | Where-Object { $_ -and (Test-MesmaPasta $_ $Pasta) })) {
                $env:Path = "$env:Path;$Pasta"
            }
        }

        # -- 6. Conferir -------------------------------------------------------------

        $Versao = & $Exe --version
        if ($LASTEXITCODE -ne 0) {
            Write-Erro @("A Fuji foi instalada mas nao respondeu.",
                         "Se o antivirus bloqueou, veja o README (secao Instalacao).",
                         "Reporte em https://github.com/$Repo/issues")
            return $false
        }
    } finally {
        Remove-Item -Recurse -Force -LiteralPath $Temp -ErrorAction SilentlyContinue
    }

    Write-Host ""
    Write-Host "+----------------------------------------------+"
    Write-Host "|   Fuji instalada!                            |"
    Write-Host "+----------------------------------------------+"
    Write-Host ""
    Write-Host "  $Versao  (em $Pasta)"
    Write-Host ""
    Write-Host "  Confira nesta mesma janela:"
    Write-Host "    fuji --version"
    Write-Host "  Se o PowerShell disser que nao conhece 'fuji', feche e abra de novo."
    Write-Host ""
    Write-Host "  Para atualizar, rode este instalador de novo."
    Write-Host ""
    return $true
}

$FujiOk = Install-Fuji
if ($PSCommandPath -and -not $FujiOk) { exit 1 }
