[CmdletBinding()]
param(
    [Parameter(Mandatory)] [string] $Image,
    [Parameter(Mandatory)] [string] $BackupManifest,
    [string] $FirmwareManifest = 'keyboard/artifacts/firmware-manifest.json',
    [string] $OpenOcd,
    [string] $Python,
    [switch] $AllowStm32Overwrite,
    [switch] $PrepareOnly
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if (-not $PrepareOnly -and -not $AllowStm32Overwrite) {
    throw 'STM32-Flashen löscht Anwendungsseiten. Nur bewusst mit -AllowStm32Overwrite ausführen; verifiziertes Originalbackup ist Pflicht.'
}
if (-not $Python) {
    if ($env:IDF_PYTHON_ENV_PATH) { $Python = Join-Path $env:IDF_PYTHON_ENV_PATH 'Scripts/python.exe' }
    else { $Python = (Get-Command python -ErrorAction Stop).Source }
}
$Python = (Resolve-Path -LiteralPath $Python).ProviderPath
$projectRoot = Split-Path -Parent $PSScriptRoot
$imagePath = (Resolve-Path -LiteralPath $Image).ProviderPath
$backupPath = (Resolve-Path -LiteralPath $BackupManifest).ProviderPath
$manifestPath = (Resolve-Path -LiteralPath $FirmwareManifest).ProviderPath
$runName = (Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssfffZ') + '-' + [guid]::NewGuid().ToString('N').Substring(0,8)
$runDirectory = 'program-runs/' + $runName
$savedPlan = [Environment]::GetEnvironmentVariable('KEEBDECK_PROGRAM_PLAN', 'Process')
$savedAllow = [Environment]::GetEnvironmentVariable('KEEBDECK_ALLOW_STM32_OVERWRITE', 'Process')
Push-Location -LiteralPath $projectRoot
try {
    & $Python scripts/prepare-keyboard-image.py prepare --image $imagePath --firmware-manifest $manifestPath --backup-manifest $backupPath --directory $runDirectory
    if ($LASTEXITCODE -ne 0) { throw 'Image-/Backup-Prüfung fehlgeschlagen; kein Gerät geöffnet.' }
    if ($PrepareOnly) { Write-Output "Nur vorbereitet, kein Gerät geöffnet: $runDirectory"; return }
    if (-not $OpenOcd) { $OpenOcd = (Get-Command openocd.exe -ErrorAction Stop).Source }
    $OpenOcd = (Resolve-Path -LiteralPath $OpenOcd).ProviderPath
    Write-Warning 'Die geprüften STM32-Anwendungsseiten werden gelöscht und neu beschrieben. EEPROM und Option Bytes müssen unverändert bleiben. Die CPU bleibt zur Host-Verifikation angehalten.'
    $env:KEEBDECK_PROGRAM_PLAN = $runDirectory + '/write-plan.tcl'
    $env:KEEBDECK_ALLOW_STM32_OVERWRITE = '1'
    & $OpenOcd -l ($runDirectory + '/program.log') -f scripts/openocd/program-keyboard.cfg -f scripts/openocd/program-keyboard.tcl
    if ($LASTEXITCODE -ne 0) { throw "OpenOCD abgebrochen; CPU nicht automatisch neu starten. Siehe $runDirectory/program.log" }
    & $Python scripts/prepare-keyboard-image.py verify --directory $runDirectory
    if ($LASTEXITCODE -ne 0) { throw 'Readback-/EEPROM-/Option-Byte-Verifikation fehlgeschlagen; CPU angehalten lassen.' }
    Write-Output "STM32 verifiziert; kein automatischer Neustart. Nachweis: $runDirectory/verification.json"
} finally {
    [Environment]::SetEnvironmentVariable('KEEBDECK_PROGRAM_PLAN', $savedPlan, 'Process')
    [Environment]::SetEnvironmentVariable('KEEBDECK_ALLOW_STM32_OVERWRITE', $savedAllow, 'Process')
    Pop-Location
}
