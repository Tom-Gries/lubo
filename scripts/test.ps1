[CmdletBinding()]
param(
    [switch]$Device,
    [string]$Port = 'COM7',
    [switch]$SkipBuild,
    [switch]$Server
)

$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$checks = [System.Collections.Generic.List[string]]::new()
$elapsed = [Diagnostics.Stopwatch]::StartNew()

function Invoke-Check {
    param([string]$Name, [scriptblock]$Action)
    Write-Host "`n--- $Name ---" -ForegroundColor Cyan
    & $Action
    $checks.Add($Name)
    Write-Host "OK: $Name" -ForegroundColor Green
}

function Invoke-Native {
    param([string]$Executable, [string[]]$ArgumentList)
    & $Executable @ArgumentList
    if ($LASTEXITCODE -ne 0) {
        throw "Pruefung fehlgeschlagen: $Executable (Exit $LASTEXITCODE)."
    }
}

Push-Location $projectRoot
try {
    Invoke-Check 'Texteingabe: Entwurf und Cursor' {
        & (Join-Path $projectRoot 'tests/editor-host/run.ps1')
    }
    Invoke-Check 'Seitensteuerung und Display-Rueckmeldung' {
        & (Join-Path $projectRoot 'tests/ui-controller-host/run.ps1')
    }
    Invoke-Check 'KeebDeck-Tastatur' {
        & (Join-Path $projectRoot 'tests/chat_keyboard/run.ps1')
    }
    Invoke-Check 'Ruhemodus und Nachrichtenhinweis' {
        & (Join-Path $projectRoot 'tests/activity-host/run.ps1')
    }
    Invoke-Check 'Pferdespiel: Animation und Karottenvorrat' {
        & (Join-Path $projectRoot 'tests/horse-host/run.ps1')
    }
    Invoke-Check 'WLAN-Zustaende und Speicherung' {
        & (Join-Path $projectRoot 'tests/wifi-host/run.ps1')
    }
    Invoke-Check 'WLAN-Einrichtungsdialog' {
        & (Join-Path $projectRoot 'tests/wifi-ui-host/run.ps1')
    }

    $nodeCommand = Get-Command node.exe -ErrorAction SilentlyContinue
    $papaPage = Join-Path $projectRoot 'chat-test/index.html'
    if ($nodeCommand -and (Test-Path -LiteralPath $papaPage)) {
        Invoke-Check 'Papa-Seite: JavaScript-Syntax' {
            $html = [IO.File]::ReadAllText($papaPage)
            $module = [regex]::Match($html, '(?s)<script\s+type="module"\s*>(.*?)</script>')
            if (-not $module.Success) { throw 'JavaScript-Modul der Papa-Seite nicht gefunden.' }
            $artifactRoot = Join-Path $projectRoot '.pio/papa-host-tests'
            [IO.Directory]::CreateDirectory($artifactRoot) | Out-Null
            $modulePath = Join-Path $artifactRoot 'papa.mjs'
            [IO.File]::WriteAllText($modulePath, $module.Groups[1].Value, [Text.UTF8Encoding]::new($false))
            Invoke-Native $nodeCommand.Source @('--check', $modulePath)
        }
    }

    if (-not $SkipBuild) {
        Invoke-Check 'LuBo-Firmware bauen' {
            $platformioExecutable = Join-Path $env:USERPROFILE '.platformio/penv/Scripts/platformio.exe'
            if (-not (Test-Path -LiteralPath $platformioExecutable)) {
                $platformioCommand = Get-Command platformio.exe, pio.exe -ErrorAction SilentlyContinue |
                    Select-Object -First 1
                if (-not $platformioCommand) { throw 'PlatformIO nicht gefunden.' }
                $platformioExecutable = $platformioCommand.Source
            }
            Invoke-Native $platformioExecutable @('run')
        }
    }

    if ($Server) {
        Invoke-Check 'Server: Format, HTTP-Tests und TypeScript' {
            $pnpmCommand = Get-Command pnpm.cmd, pnpm.ps1 -ErrorAction SilentlyContinue |
                Select-Object -First 1
            if (-not $pnpmCommand) { throw 'pnpm nicht gefunden.' }
            Push-Location (Join-Path $projectRoot 'server')
            try {
                foreach ($taskName in @('check', 'test', 'build')) {
                    Invoke-Native $pnpmCommand.Source @($taskName)
                }
            } finally { Pop-Location }
        }
    }

    if ($Device) {
        Invoke-Check 'LuBo: zwei Neustarts und gespeicherter Nachrichtenstand' {
            $devicePython = Join-Path $env:USERPROFILE '.platformio/penv/Scripts/python.exe'
            if (-not (Test-Path -LiteralPath $devicePython)) {
                throw 'PlatformIO-Python mit pyserial nicht gefunden.'
            }
            Invoke-Native $devicePython @((Join-Path $projectRoot 'tests/chat-device/check.py'), '--port', $Port)
        }
    }

    Write-Host "`n$($checks.Count) Pruefungen bestanden ($([math]::Round($elapsed.Elapsed.TotalSeconds, 1)) s)." -ForegroundColor Green
    $global:LASTEXITCODE = 0
} catch {
    Write-Host "`nFEHLER: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "$($checks.Count) Pruefungen waren davor erfolgreich."
    $global:LASTEXITCODE = 1
    exit 1
} finally {
    Pop-Location
}
