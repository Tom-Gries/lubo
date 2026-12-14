param([string]$Compiler)
$ErrorActionPreference = 'Stop'
& (Join-Path $PSScriptRoot 'verify-upstream.ps1')
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$stubRoot = Join-Path $PSScriptRoot 'stubs'
$probeRoot = Join-Path $projectRoot 'components/debug_probe'
$buildRoot = Join-Path $projectRoot ('.pio/host-tests/' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $buildRoot | Out-Null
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
$testExecutable = Join-Path $buildRoot 'reset_gpio_test.exe'
$arguments = @('/nologo', '/std:c11', '/W3', '/D_CRT_SECURE_NO_WARNINGS',
    ('/FI' + (Join-Path $stubRoot 'host_esp.h')), ('/I' + $stubRoot), ('/I' + $probeRoot),
    ('/I' + (Join-Path $probeRoot 'include')), ('/I' + (Join-Path $probeRoot 'DAP/Config')),
    ('/I' + (Join-Path $probeRoot 'DAP/Include')), ('/Fe:' + $testExecutable),
    (Join-Path $PSScriptRoot 'reset_gpio_test.c'), (Join-Path $probeRoot 'debug_gpio.c'),
    (Join-Path $probeRoot 'DAP/Source/DAP.c'))
Push-Location $buildRoot
try {
    & $Compiler @arguments
    if ($LASTEXITCODE -ne 0) { throw "Native test compilation failed ($LASTEXITCODE)." }
    & $testExecutable
    if ($LASTEXITCODE -ne 0) { throw "Native regression checks failed ($LASTEXITCODE)." }
    foreach ($scenario in @('occupied-channel', 'allocation-failure')) {
        & $testExecutable $scenario
        if ($LASTEXITCODE -ne 77) { throw "Expected driver guard for '$scenario', got $LASTEXITCODE." }
        Write-Host "PASS: $scenario fails closed"
    }
    Write-Host "Native test artifacts: $buildRoot"
    $global:LASTEXITCODE = 0
} finally { Pop-Location }



