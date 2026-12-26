<#
.SYNOPSIS
    Installs Fuji without needing Python (Windows).
.DESCRIPTION
    Downloads the Fuji package from the GitHub releases page, checks the SHA-256,
    extracts it into %LOCALAPPDATA%\Programs\Fuji and puts that folder in the
    user's PATH (no administrator needed). Run it again to update.

    Use (one line, pasted straight into PowerShell):
        irm https://raw.githubusercontent.com/NovaDev27/fuji/master/install.ps1 | iex

    Pasted directly (without "powershell -c" around it) the script runs in the
    window itself: "fuji" already works in it, and the default execution policy
    (Restricted) does not get in the way, because nothing runs as a .ps1 file.
    The form "powershell -ExecutionPolicy Bypass -c ..." failed with a parse
    error on a real Windows 11 (2026-12-14) and was removed from the README.

    Options, as environment variables (set before the command above):
        $env:FUJI_VERSION = "v0.3.0"   installs that version (default: the latest stable;
                                       if there is no stable one yet, the newest pre-release)
        $env:FUJI_DEST = "C:\..."      installs into another folder
        $env:FUJI_NO_PATH = "1"        leaves the PATH alone
        $env:FUJI_UNINSTALL = "1"      removes Fuji and takes the folder out of the PATH

    Working on Fuji's own code (with Python): use install-dev.ps1.

    The file has no accented letters on purpose: Windows PowerShell 5 reads a
    script without a BOM as ANSI and would garble them.
#>

# Everything is inside a function: with "irm | iex", an "exit" would close the
# person's PowerShell window. We only leave with an error code when running as a
# file (.\install.ps1), which is what CI does.
function Install-Fuji {
    $ErrorActionPreference = "Stop"
    $ProgressPreference = "SilentlyContinue"   # the progress bar makes downloads very slow on PowerShell 5
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

    $Repo = "NovaDev27/fuji"

    $WantVersion = $env:FUJI_VERSION
    $Dest = $env:FUJI_DEST
    $NoPath = $env:FUJI_NO_PATH -eq "1"
    $Uninstall = $env:FUJI_UNINSTALL -eq "1"

    if (-not $Dest) { $Dest = Join-Path $env:LOCALAPPDATA "Programs\Fuji" }
    $Folder = Join-Path $Dest "fuji"              # the package brings the folder fuji\

    # fuji.cmd since 2.1.1, fuji.exe before that ($env:FUJI_VERSION can ask for an old one).
    function Get-Launcher([string]$In) {
        foreach ($n in "fuji.cmd", "fuji.exe") {
            $p = Join-Path $In $n
            if (Test-Path -LiteralPath $p) { return $p }
        }
    }

    function Write-FujiError([string[]]$Lines) {
        Write-Host ""
        Write-Host "== FUJI ERROR ================================"
        foreach ($l in $Lines) { Write-Host "  $l" }
        Write-Host "=============================================="
    }

    function Get-UserPath {
        # Reads from the registry without expanding %VARIABLES%, so the PATH is not damaged when written back.
        $key = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey("Environment")
        $value = $key.GetValue("Path", "", [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
        $key.Close()
        return [string]$value
    }

    function Set-UserPath([string]$Value) {
        $key = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey("Environment", $true)
        $key.SetValue("Path", $Value, [Microsoft.Win32.RegistryValueKind]::ExpandString)
        $key.Close()
        # Tells the open windows (Explorer, new terminals) that the PATH changed.
        [Environment]::SetEnvironmentVariable("FUJI_PATH_NOTICE", "1", "User")
        [Environment]::SetEnvironmentVariable("FUJI_PATH_NOTICE", $null, "User")
    }

    function Test-SameFolder([string]$A, [string]$B) {
        $x = [Environment]::ExpandEnvironmentVariables($A).TrimEnd("\")
        $y = [Environment]::ExpandEnvironmentVariables($B).TrimEnd("\")
        return $x -ieq $y
    }

    # -- Uninstall -------------------------------------------------------------

    if ($Uninstall) {
        # Only deletes what Fuji created: $Dest may be a folder of the person's
        # (FUJI_DEST), with other files inside.
        if (Get-Launcher $Folder) {
            try {
                Remove-Item -Recurse -Force -LiteralPath $Folder
            } catch {
                Write-FujiError @("Could not delete $Folder.",
                                  "Close the terminals that are running Fuji and run this again.")
                return $false
            }
        }
        # What the two-click installer registered, if it was the one that installed here.
        $apps = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Fuji"
        $location = (Get-ItemProperty -LiteralPath $apps -ErrorAction SilentlyContinue).InstallLocation
        if ($location -and (Test-SameFolder $location $Dest)) {
            Remove-Item -Recurse -Force -LiteralPath $apps
            $types = "Fuji.Program", "Fuji.Programa"          # the second one: before 2.1
            foreach ($type in $types) {
                $key = "HKCU:\Software\Classes\$type"
                if (Test-Path -LiteralPath $key) { Remove-Item -Recurse -Force -LiteralPath $key }
            }
            $fj = "HKCU:\Software\Classes\.fj"
            if ((Get-ItemProperty -LiteralPath $fj -ErrorAction SilentlyContinue).'(default)' -in $types) {
                # Remove-ItemProperty cannot delete the "(default)" value.
                $key = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey($fj.Substring("HKCU:\".Length), $true)
                $key.DeleteValue("", $false)
                $key.Close()
            }
            foreach ($file in (Join-Path ([Environment]::GetFolderPath("Programs")) "Fuji.lnk"),
                              (Join-Path $Dest "uninstall.exe"),
                              (Join-Path $Dest "desinstalar.exe")) {
                if (Test-Path -LiteralPath $file) { Remove-Item -Force -LiteralPath $file }
            }
        }
        if ((Test-Path -LiteralPath $Dest) -and -not (Get-ChildItem -Force -LiteralPath $Dest)) {
            Remove-Item -Force -LiteralPath $Dest
        }
        if (-not $NoPath) {
            $parts = @((Get-UserPath) -split ";" | Where-Object { $_ -and -not (Test-SameFolder $_ $Folder) })
            Set-UserPath ($parts -join ";")
            $env:Path = (@($env:Path -split ";" | Where-Object { $_ -and -not (Test-SameFolder $_ $Folder) })) -join ";"
        }
        Write-Host "Fuji removed from $Dest."
        return $true
    }

    # -- 1. Which package -------------------------------------------------------

    $arch = $env:PROCESSOR_ARCHITEW6432
    if (-not $arch) { $arch = $env:PROCESSOR_ARCHITECTURE }
    if ($arch -eq "ARM64") {
        Write-Host "  Windows ARM: using the x64 package (Windows runs it through emulation)."
    } elseif ($arch -ne "AMD64") {
        Write-FujiError @("This Windows is 32-bit ($arch).",
                          "The ready-made Fuji only exists for 64 bits. Install it with Python:",
                          "  https://github.com/$Repo#install")
        return $false
    }
    $Suffix = "-windows-x64.zip"

    # -- 2. Which version -------------------------------------------------------

    $Tag = $WantVersion
    try {
        if (-not $Tag) {
            # 1st: the site address /releases/latest redirects to the tag of the latest
            # stable version (it does not spend the API limit of 60 requests per hour,
            # which a whole classroom behind the same IP would use up).
            try {
                $r = Invoke-WebRequest -UseBasicParsing -Method Head "https://github.com/$Repo/releases/latest"
                if ($r.BaseResponse.ResponseUri) { $final = $r.BaseResponse.ResponseUri.AbsoluteUri }   # PowerShell 5
                else { $final = $r.BaseResponse.RequestMessage.RequestUri.AbsoluteUri }                  # PowerShell 7
                if ($final -match "/releases/tag/([^/?#]+)") { $Tag = [Uri]::UnescapeDataString($Matches[1]) }
            } catch { }
            if (-not $Tag) {
                # No stable version yet: take the newest release (it may be a pre-release).
                # 2nd: the API, which only lists releases already published.
                try {
                    $list = Invoke-RestMethod -UseBasicParsing "https://api.github.com/repos/$Repo/releases?per_page=10"
                    $Tag = @($list | Where-Object { -not $_.draft })[0].tag_name
                } catch { }
                if (-not $Tag) {
                    # 3rd: the API refuses (403) whoever passed 60 requests per hour from
                    # the same IP, and many people share an IP through their provider. The
                    # site's releases.atom feed has no such limit and goes from the newest
                    # to the oldest. It also lists tags that are not a release yet (the
                    # minutes while the packages are being built), so only the first one
                    # that already has SHA256SUMS.txt published counts.
                    $feed = (Invoke-WebRequest -UseBasicParsing "https://github.com/$Repo/releases.atom").Content
                    $candidates = [regex]::Matches($feed, '/releases/tag/([^"/?#]+)"') |
                        ForEach-Object { [Uri]::UnescapeDataString($_.Groups[1].Value) } |
                        Select-Object -Unique -First 5
                    foreach ($c in $candidates) {
                        try {
                            Invoke-WebRequest -UseBasicParsing -Method Head "https://github.com/$Repo/releases/download/$c/SHA256SUMS.txt" | Out-Null
                            $Tag = $c
                            break
                        } catch { }
                    }
                }
                if ($Tag) { Write-Host "  There is no stable version yet; installing the pre-release $Tag." }
            }
        }
    } catch {
        Write-FujiError @("Could not talk to GitHub.", "Check your internet and run this again.",
                          "Detail: $($_.Exception.Message)")
        return $false
    }
    if (-not $Tag) {
        Write-FujiError @("Found no published version at https://github.com/$Repo/releases")
        return $false
    }

    $Base = "https://github.com/$Repo/releases/download/$Tag"
    $Temp = Join-Path ([IO.Path]::GetTempPath()) ("fuji-install-" + [Guid]::NewGuid().ToString("N"))
    New-Item -ItemType Directory -Path $Temp | Out-Null

    try {
        # -- 3. Download and check the SHA-256 ------------------------------------

        Write-Host "  -> Downloading Fuji $Tag..."
        try {
            $sums = (Invoke-WebRequest -UseBasicParsing "$Base/SHA256SUMS.txt").Content
            if ($sums -is [byte[]]) { $sums = [Text.Encoding]::UTF8.GetString($sums) }
        } catch {
            Write-FujiError @("Could not find version $Tag (or it has no SHA256SUMS.txt).",
                              "Published versions: https://github.com/$Repo/releases")
            return $false
        }
        $line = @($sums -split "`n" | Where-Object { $_.Trim().EndsWith($Suffix) })[0]
        if (-not $line) {
            Write-FujiError @("Version $Tag has no package for Windows x64.")
            return $false
        }
        $Expected, $Name = $line.Trim() -split "\s+\*?", 2
        $Package = Join-Path $Temp $Name
        try {
            Invoke-WebRequest -UseBasicParsing "$Base/$Name" -OutFile $Package
        } catch {
            Write-FujiError @("The download of $Name failed.", "Check your internet and run this again.",
                              "Detail: $($_.Exception.Message)")
            return $false
        }

        $Actual = (Get-FileHash -Algorithm SHA256 -LiteralPath $Package).Hash
        if ($Actual -ine $Expected) {
            Write-FujiError @("The downloaded file does not match the published SHA-256.",
                              "Expected: $Expected",
                              "Got:      $Actual",
                              "Nothing was installed. Try again; if it happens again, report it at",
                              "  https://github.com/$Repo/issues")
            return $false
        }
        Write-Host "  OK SHA-256 matches"

        # -- 4. Extract and swap the folder ----------------------------------------

        $New = Join-Path $Temp "extracted"
        Expand-Archive -LiteralPath $Package -DestinationPath $New
        if (-not (Get-Launcher (Join-Path $New "fuji"))) {
            Write-FujiError @("The package $Name came without the fuji program.", "Report it at https://github.com/$Repo/issues")
            return $false
        }
        New-Item -ItemType Directory -Force -Path $Dest | Out-Null
        if (Test-Path -LiteralPath $Folder) {
            try {
                Remove-Item -Recurse -Force -LiteralPath $Folder
            } catch {
                Write-FujiError @("Could not replace the old version in $Folder.",
                                  "Close the terminals that are running Fuji and run this again.")
                return $false
            }
        }
        Move-Item -LiteralPath (Join-Path $New "fuji") -Destination $Folder
        $Exe = Get-Launcher $Folder

        # Fuji came from the two-click installer before: the right-click menu, the Start
        # Menu and "Installed apps" still point to the fuji.exe that is gone.
        $old = Join-Path $Folder "fuji.exe"
        $icon = Join-Path $Folder "fuji.ico"
        if ($Exe -ne $old) {
            foreach ($menu in "Fuji.Program\shell\run", "Fuji.Programa\shell\rodar") {    # the second one: before 2.1
                $key = "HKCU:\Software\Classes\$menu"
                if (-not (Test-Path -LiteralPath "$key\command")) { continue }
                $command = [string](Get-Item -LiteralPath "$key\command").GetValue("", "", "DoNotExpandEnvironmentNames")
                if (-not $command.Contains($old)) { continue }
                $type = "HKCU:\Software\Classes\" + $menu.Split("\")[0]
                Set-ItemProperty -LiteralPath "$key\command" -Name "(default)" -Value $command.Replace($old, $Exe) -Type ExpandString
                Set-ItemProperty -LiteralPath $key -Name "(default)" -Value "Run with Fuji"
                Set-ItemProperty -LiteralPath $type -Name "(default)" -Value "Fuji program"
                if (Test-Path -LiteralPath "$type\DefaultIcon") {
                    Set-ItemProperty -LiteralPath "$type\DefaultIcon" -Name "(default)" -Value "`"$icon`""
                }
            }
            $lnk = Join-Path ([Environment]::GetFolderPath("Programs")) "Fuji.lnk"
            if (Test-Path -LiteralPath $lnk) {
                $s = (New-Object -ComObject WScript.Shell).CreateShortcut($lnk)
                if ($s.TargetPath -ieq $old) {
                    $s.TargetPath = $Exe
                    $s.IconLocation = $icon
                    $s.Description = "Fuji, the language that understands physics"
                    $s.Save()
                }
            }
            $apps = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Fuji"
            $app = Get-ItemProperty -LiteralPath $apps -ErrorAction SilentlyContinue
            if ($app.InstallLocation -and (Test-SameFolder $app.InstallLocation $Dest) -and
                ([string]$app.DisplayIcon).Contains($old)) {
                # The old uninstaller looks for fuji.exe and would leave the folder behind.
                $remove = "powershell.exe -NoProfile -Command `"`$env:FUJI_UNINSTALL='1'; `$env:FUJI_DEST='" +
                    $Dest.Replace("'", "''") + "'; irm https://raw.githubusercontent.com/$Repo/master/install.ps1 | iex`""
                Set-ItemProperty -LiteralPath $apps -Name DisplayIcon -Value $icon
                Set-ItemProperty -LiteralPath $apps -Name UninstallString -Value $remove
                Set-ItemProperty -LiteralPath $apps -Name QuietUninstallString -Value $remove
            }
        }

        # -- 5. PATH ---------------------------------------------------------------

        if (-not $NoPath) {
            $current = Get-UserPath
            $already = @($current -split ";" | Where-Object { $_ -and (Test-SameFolder $_ $Folder) })
            if ($already.Count -eq 0) {
                if ($current -and -not $current.EndsWith(";")) { $current += ";" }
                Set-UserPath ($current + $Folder)
                Write-Host "  OK $Folder added to the user's PATH"
            }
            if (-not (@($env:Path -split ";") | Where-Object { $_ -and (Test-SameFolder $_ $Folder) })) {
                $env:Path = "$env:Path;$Folder"
            }
        }

        # -- 6. Check ---------------------------------------------------------------

        $Version = & $Exe --version
        if ($LASTEXITCODE -ne 0) {
            Write-FujiError @("Fuji was installed but did not answer.",
                              "If the antivirus blocked it, allow Fuji there and run this again.",
                              "Report it at https://github.com/$Repo/issues")
            return $false
        }
        $apps = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Fuji"
        $location = (Get-ItemProperty -LiteralPath $apps -ErrorAction SilentlyContinue).InstallLocation
        if ($location -and (Test-SameFolder $location $Dest)) {
            Set-ItemProperty -LiteralPath $apps -Name DisplayVersion -Value ([string]$Version).Replace("Fuji ", "")
        }
    } finally {
        Remove-Item -Recurse -Force -LiteralPath $Temp -ErrorAction SilentlyContinue
    }

    Write-Host ""
    Write-Host "+----------------------------------------------+"
    Write-Host "|   Fuji installed!                            |"
    Write-Host "+----------------------------------------------+"
    Write-Host ""
    Write-Host "  $Version  (in $Folder)"
    Write-Host ""
    Write-Host "  Check in this same window:"
    Write-Host "    fuji --version"
    Write-Host "  If PowerShell says it does not know 'fuji', close it and open it again."
    Write-Host ""
    Write-Host "  To update, run this installer again."
    Write-Host ""
    return $true
}

$FujiOk = Install-Fuji
if ($PSCommandPath -and -not $FujiOk) { exit 1 }
