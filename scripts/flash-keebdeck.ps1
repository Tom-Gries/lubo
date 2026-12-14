[CmdletBinding()]
param(
    [Alias('Name')]
    [ValidatePattern('^[A-Za-z0-9_-]+$')]
    [string] $Board = 'keebdeck',
    [string] $Image = 'keyboard/artifacts/keebdeck_basic_i2c.bin',
    [string] $OpenOcd,
    [string] $Python
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
if (-not $Python) {
    $Python = Join-Path $env:USERPROFILE '.platformio/penv/Scripts/python.exe'
    if (-not (Test-Path -LiteralPath $Python)) { $Python = (Get-Command python -ErrorAction Stop).Source }
}
if (-not $OpenOcd) {
    $OpenOcd = Join-Path $projectRoot '.tools/openocd/bin/openocd.exe'
    if (-not (Test-Path -LiteralPath $OpenOcd)) { $OpenOcd = (Get-Command openocd.exe -ErrorAction Stop).Source }
}
$Python = (Resolve-Path -LiteralPath $Python).ProviderPath
$OpenOcd = (Resolve-Path -LiteralPath $OpenOcd).ProviderPath
$relativeDirectory = 'backups/' + $Board + '-' + [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssfffZ')
$previousBackupDirectory = [Environment]::GetEnvironmentVariable('KEEBDECK_BACKUP_DIRECTORY', 'Process')

function Invoke-KeebDeckReadStep {
    param([Parameter(Mandatory)] [string] $LogPath)

    & $OpenOcd -l $LogPath -f scripts/openocd/keebdeck-boot-readonly.cfg -f scripts/openocd/identify-boot.tcl
    if ($LASTEXITCODE -eq 0) { return }
    if (Test-Path -LiteralPath $LogPath) {
        $diagnostic = Get-Content -LiteralPath $LogPath -Raw
        if ($diagnostic -match 'Error connecting DP: cannot read IDR') {
            throw "S3 erkannt, aber kein STM32-SWD-Debugport erreichbar. Nichts geschrieben; Leseschutz noch nicht bestimmbar. KeebDeck komplett stromlos mit geschlossenen BOOT-Pads neu starten und GPIO8->IO, GPIO10->CLK, GND sowie 3V3 pruefen. Log: $LogPath"
        }
        Write-Host ((Get-Content -LiteralPath $LogPath -Tail 14) -join [Environment]::NewLine)
    }
    throw "STM32 nicht sicher lesbar. Nichts geschrieben. Abbruch: $LogPath"
}

Push-Location -LiteralPath $projectRoot
try {
    Write-Host 'Voraussetzung: KeebDeck mit geschlossenen BOOT-Kontakten eingeschaltet, danach BOOT-Bruecke entfernt.'
    Write-Warning 'Dieses Skript sichert die Platine und ueberschreibt danach ihre Anwendungsfirmware. Bei Schutz/Unklarheit wird abgebrochen.'
    New-Item -ItemType Directory -Path $relativeDirectory -ErrorAction Stop | Out-Null

    # Repeat the first board's separate calls: identify only, double backup,
    # host validation, then the existing program-keyboard.ps1 writer.
    # An inherited backup variable must not turn identification into a dump.
    Write-Host '1/4: STM32 in eigenem OpenOCD-Aufruf identifizieren und Leseschutz pruefen ...'
    Remove-Item -LiteralPath Env:KEEBDECK_BACKUP_DIRECTORY -ErrorAction SilentlyContinue
    Invoke-KeebDeckReadStep -LogPath ($relativeDirectory + '/identify.log')

    Write-Host '2/4: In neuem OpenOCD-Aufruf erneut pruefen und zweimal sichern ...'
    $env:KEEBDECK_BACKUP_DIRECTORY = Join-Path $projectRoot $relativeDirectory
    Invoke-KeebDeckReadStep -LogPath ($relativeDirectory + '/read.log')
    Remove-Item -LiteralPath Env:KEEBDECK_BACKUP_DIRECTORY -ErrorAction SilentlyContinue
    & $Python scripts/prepare-keyboard-image.py backup --directory $relativeDirectory
    if ($LASTEXITCODE -ne 0) { throw 'Sicherung nicht verifiziert; es wird nichts geschrieben.' }
    Write-Host '3/4: Bisherigen Schreibaufruf starten und Firmware vollstaendig zuruecklesen ...'
    & (Join-Path $PSScriptRoot 'program-keyboard.ps1') -Image $Image -BackupManifest ($relativeDirectory + '/backup-verified.json') -Python $Python -OpenOcd $OpenOcd -AllowStm32Overwrite
    Write-Host '4/4 FERTIG: Firmware geschrieben und zurueckgelesen. Fuer Normalbetrieb Strom aus/ein, BOOT-Kontakte offen lassen.'
} finally {
    if ($null -eq $previousBackupDirectory) {
        Remove-Item -LiteralPath Env:KEEBDECK_BACKUP_DIRECTORY -ErrorAction SilentlyContinue
    } else {
        [Environment]::SetEnvironmentVariable('KEEBDECK_BACKUP_DIRECTORY', $previousBackupDirectory, 'Process')
    }
    Pop-Location
}
