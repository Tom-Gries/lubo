param([string]$Compiler)
$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$targetRoot = Join-Path $projectRoot 'keyboard/keebdeck_basic_i2c'
$stubRoot = Join-Path $PSScriptRoot 'stubs'
$buildRoot = Join-Path $projectRoot ('.pio/keyboard-host-tests/' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Force -Path $buildRoot | Out-Null

$definition = Get-Content -LiteralPath (Join-Path $targetRoot 'keyboard.json') -Raw | ConvertFrom-Json
if (($definition.matrix_pins.cols -join ',') -ne 'A13,A14,B3,A1,A2,A3,A4,A5,A6,A7,B0,B1' -or
    ($definition.matrix_pins.rows -join ',') -ne 'A0,F1,F0,B8,B5,B4') {
    throw 'The target no longer matches the original Basic 6x12 matrix.'
}
if (-not $Compiler) {
    $nativeCompiler = Get-Command cl.exe -ErrorAction SilentlyContinue
    if ($nativeCompiler) { $Compiler = $nativeCompiler.Source }
    else {
        $visualStudioRoots = @(${env:ProgramFiles(x86)}, $env:ProgramFiles) |
            Where-Object { $_ } | ForEach-Object { Join-Path $_ 'Microsoft Visual Studio' }
        $setup = $visualStudioRoots | Where-Object { Test-Path -LiteralPath $_ } |
            ForEach-Object { Get-ChildItem -LiteralPath $_ -Filter vcvars64.bat -Recurse -ErrorAction SilentlyContinue } |
            Select-Object -First 1
        if (-not $setup) { throw 'MSVC C11 compiler not found. Use a Visual Studio Developer PowerShell.' }
        # Import compiler environment only; no project or device operation.
        $startInfo = [Diagnostics.ProcessStartInfo]::new()
        $startInfo.FileName = $env:ComSpec
        $startInfo.Arguments = '/d /s /c ""{0}" >nul && set"' -f $setup.FullName
        $startInfo.UseShellExecute = $false
        $startInfo.CreateNoWindow = $true
        $startInfo.RedirectStandardOutput = $true
        $setupProcess = [Diagnostics.Process]::Start($startInfo)
        $environmentLines = $setupProcess.StandardOutput.ReadToEnd() -split "`r?`n"
        $setupProcess.WaitForExit()
        if ($setupProcess.ExitCode -ne 0) { throw 'vcvars64.bat failed.' }
        foreach ($line in $environmentLines) {
            if ($line -match '^([^=]+)=(.*)$') {
                [Environment]::SetEnvironmentVariable($matches[1], $matches[2], 'Process')
            }
        }
        $Compiler = (Get-Command cl.exe -ErrorAction Stop).Source
    }
}

$testExecutable = Join-Path $buildRoot 'i2c_fifo_test.exe'
$arguments = @('/nologo', '/std:c11', '/W4', '/D_CRT_SECURE_NO_WARNINGS',
    ('/I' + $stubRoot), ('/I' + $targetRoot), ('/Fe:' + $testExecutable),
    (Join-Path $PSScriptRoot 'i2c_fifo_test.c'), (Join-Path $targetRoot 'i2c_slave_kbd.c'),
    (Join-Path $targetRoot 'keebdeck_basic_i2c.c'))
Push-Location $buildRoot
try {
    & $Compiler @arguments
    if ($LASTEXITCODE -ne 0) { throw "Native I2C test compilation failed ($LASTEXITCODE)." }
    & $testExecutable
    if ($LASTEXITCODE -ne 0) { throw "Native I2C regression checks failed ($LASTEXITCODE)." }
    Write-Host "Native test artifacts: $buildRoot"
} finally { Pop-Location }
