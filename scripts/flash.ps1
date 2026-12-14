[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [ValidatePattern('^COM[1-9][0-9]*$')]
    [string] $Port,
    [ValidateRange(9600, 921600)]
    [int] $Baud = 115200,
    [switch] $AllowEspOverwrite
)

. (Join-Path $PSScriptRoot 'idf-common.ps1')
if (-not $AllowEspOverwrite) {
    throw 'ESP-Flashen ersetzt die vorhandene ESP-Anwendung. Nur bei bewusster Freigabe mit -AllowEspOverwrite ausführen.'
}

$context = Get-IdfProjectContext
# Enumerate only; do not open a port or toggle reset lines during this check.
& $context.Python -c 'import sys; from serial.tools import list_ports; sys.exit(0 if any(p.device.upper() == sys.argv[1].upper() for p in list_ports.comports()) else 1)' $Port
if ($LASTEXITCODE -ne 0) {
    throw "$Port wurde nicht gefunden. Portzuordnung prüfen; es wird kein Ersatzport gewählt."
}

Write-Warning "Die vorhandene ESP32-S3-Anwendung an $Port wird überschrieben. Das KeebDeck muss für die Programmer-Installation abgetrennt bleiben."
Invoke-ProjectIdf -Context $context -Arguments @('build')
# IDF/esptool uses the configured --chip esp32s3 and refuses a different chip.
# No --force, erase-flash, STM32 commands or protection changes are performed.
Invoke-ProjectIdf -Context $context -Arguments @('-p', $Port, '-b', "$Baud", 'flash')
