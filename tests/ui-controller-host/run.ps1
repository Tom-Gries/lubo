param([string]$Compiler)
$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$buildRoot = Join-Path $projectRoot ('.pio/ui-controller-host-tests/' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $buildRoot | Out-Null
if (-not $Compiler) {
    $nativeCompiler = Get-Command cl.exe -ErrorAction SilentlyContinue
    if ($nativeCompiler) { $Compiler = $nativeCompiler.Source }
    else {
        $vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio/Installer/vswhere.exe'
        $installations = if (Test-Path -LiteralPath $vswhere) {
            & $vswhere -all -products '*' -property installationPath
        }
        $setup = if ($installations) {
            $installations | ForEach-Object { Join-Path $_ 'VC/Auxiliary/Build/vcvars64.bat' } |
                Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1 |
                ForEach-Object { Get-Item -LiteralPath $_ }
        }
        if (-not $setup) {
            foreach ($programFilesRoot in @(${env:ProgramFiles(x86)}, $env:ProgramFiles)) {
                if (-not $programFilesRoot) { continue }
                $visualStudioRoot = Join-Path $programFilesRoot 'Microsoft Visual Studio'
                if (-not (Test-Path -LiteralPath $visualStudioRoot)) { continue }
                $versions = Get-ChildItem -LiteralPath $visualStudioRoot -Directory
                foreach ($version in $versions) {
                    foreach ($edition in (Get-ChildItem -LiteralPath $version.FullName -Directory)) {
                        $candidate = Join-Path $edition.FullName 'VC/Auxiliary/Build/vcvars64.bat'
                        if (Test-Path -LiteralPath $candidate) { $setup = Get-Item -LiteralPath $candidate; break }
                    }
                    if ($setup) { break }
                }
                if ($setup) { break }
            }
        }
        if (-not $setup) { throw 'MSVC compiler not found. Use a Visual Studio Developer PowerShell.' }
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
$testExecutable = Join-Path $buildRoot 'controller_test.exe'
$arguments = @('/nologo', '/std:c++17', '/EHsc', '/W4', '/D_CRT_SECURE_NO_WARNINGS',
    ('/I' + (Join-Path $PSScriptRoot 'stubs')), ('/I' + (Join-Path $projectRoot 'include')),
    ('/Fe:' + $testExecutable), (Join-Path $PSScriptRoot 'controller_test.cpp'),
    (Join-Path $projectRoot 'src/chat_editor.cpp'),
    (Join-Path $projectRoot 'src/lubo_ui.cpp'))
Push-Location $buildRoot
try {
    & $Compiler @arguments
    if ($LASTEXITCODE -ne 0) { throw "UI controller test compilation failed ($LASTEXITCODE)." }
    foreach ($scenario in @('startup', 'pending', 'game-wifi', 'wake', 'inbox', 'frame', 'password', 'scan', 'wait-retry')) {
        & $testExecutable $scenario
        if ($LASTEXITCODE -ne 0) { throw "UI controller scenario $scenario failed ($LASTEXITCODE)." }
    }
    Write-Host "Host test artifacts: $buildRoot"
    $global:LASTEXITCODE = 0
} finally { Pop-Location }
