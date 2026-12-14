Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Get-IdfProjectContext {
    if (-not $env:IDF_PATH) {
        throw 'ESP-IDF 5.3.6 zuerst aktivieren: . <IDF-Pfad>\export.ps1. Siehe docs/windows.md.'
    }

    # Keep paths as individual arguments. The compiler/tool installation needs
    # a space-free path; the project itself successfully builds at its original
    # path with spaces. Shortening a whole Xtensa executable loses its target
    # name, so do not rewrite executable names or require DOS aliases here.
    $projectRoot = (Resolve-Path -LiteralPath (Split-Path -Parent $PSScriptRoot)).ProviderPath
    $idfRoot = (Resolve-Path -LiteralPath $env:IDF_PATH).ProviderPath
    $idfScript = Join-Path $idfRoot 'tools\idf.py'
    if (-not (Test-Path -LiteralPath $idfScript -PathType Leaf)) {
        throw "idf.py fehlt in $idfRoot."
    }

    if ($env:IDF_PYTHON_ENV_PATH) {
        $pythonPath = Join-Path $env:IDF_PYTHON_ENV_PATH 'Scripts\python.exe'
    } else {
        $pythonPath = (Get-Command python -ErrorAction Stop).Source
    }
    if (-not (Test-Path -LiteralPath $pythonPath -PathType Leaf)) {
        throw "Python fehlt: $pythonPath. ESP-IDF-Umgebung erneut aktivieren."
    }
    $versionText = & $pythonPath $idfScript --version 2>&1
    if ($LASTEXITCODE -ne 0 -or ($versionText -join "`n").Trim() -ne 'ESP-IDF v5.3.6') {
        throw "ESP-IDF v5.3.6 erforderlich. Gefunden: $($versionText -join ' ')"
    }

    return [pscustomobject]@{
        ProjectRoot = $projectRoot
        Python = $pythonPath
        IdfScript = $idfScript
        BuildDirectory = Join-Path $projectRoot 'build'
    }
}

function Invoke-ProjectIdf {
    param([Parameter(Mandatory)] $Context, [Parameter(Mandatory)] [string[]] $Arguments)
    & $Context.Python $Context.IdfScript -C $Context.ProjectRoot -B $Context.BuildDirectory @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "ESP-IDF fehlgeschlagen (Exitcode $LASTEXITCODE)."
    }
}
