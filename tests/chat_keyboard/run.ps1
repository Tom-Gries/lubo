param([string]$Compiler)
$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$buildRoot = Join-Path $projectRoot '.pio/chat-keyboard-tests'
New-Item -ItemType Directory -Force -Path $buildRoot | Out-Null
if (-not $Compiler) {
    $nativeCompiler = Get-Command cl.exe -ErrorAction SilentlyContinue
    if (-not $nativeCompiler) {
        $vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio/Installer/vswhere.exe'
        $installationRoots = & $vswhere -all -products '*' -property installationPath
        $setup = $installationRoots | ForEach-Object { Join-Path $_ 'VC/Auxiliary/Build/vcvars64.bat' } |
            Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
        if (-not $setup) { throw 'MSVC not found; run in a Visual Studio Developer PowerShell.' }
        $startInfo = [Diagnostics.ProcessStartInfo]::new()
        $startInfo.FileName = $env:ComSpec
        $startInfo.Arguments = '/d /s /c ""{0}" >nul && set"' -f $setup
        $startInfo.UseShellExecute = $false
        $startInfo.CreateNoWindow = $true
        $startInfo.RedirectStandardOutput = $true
        $setupProcess = [Diagnostics.Process]::Start($startInfo)
        $environmentLines = $setupProcess.StandardOutput.ReadToEnd() -split "`r?`n"
        $setupProcess.WaitForExit()
        if ($setupProcess.ExitCode -ne 0) { throw 'vcvars64.bat failed.' }
        foreach ($line in $environmentLines) {
            if ($line -match '^([^=]+)=(.*)$') { [Environment]::SetEnvironmentVariable($matches[1], $matches[2], 'Process') }
        }
    }
    $Compiler = (Get-Command cl.exe -ErrorAction Stop).Source
}
$testExecutable = Join-Path $buildRoot 'decoder_test.exe'
$arguments = @('/nologo', '/std:c++17', '/EHsc', '/W4', ('/I' + (Join-Path $PSScriptRoot 'stubs')),
    ('/I' + (Join-Path $projectRoot 'include')), ('/Fe:' + $testExecutable), (Join-Path $PSScriptRoot 'decoder_test.cpp'))
Push-Location $buildRoot
try {
    & $Compiler @arguments
    if ($LASTEXITCODE -ne 0) { throw "Keyboard decoder test compilation failed ($LASTEXITCODE)." }
    & $testExecutable
    if ($LASTEXITCODE -ne 0) { throw "Keyboard decoder test failed ($LASTEXITCODE)." }
} finally { Pop-Location }
