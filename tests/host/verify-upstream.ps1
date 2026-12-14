# SHA-256 values computed from raw git blobs (git show via binary subprocess
# output) at upstream commit 09a160432555ba936a47a1b32ca7fbf17922d709.
# Only CRLF -> LF is normalized, to permit normal Windows/Git checkouts.
$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$expectedHashes = [ordered]@{
    'components/debug_probe/DAP/Source/DAP.c' = '8EE4255DACB95029EC4BFEB6C0F86EB43ABFA41E21D087D8C908BF36BD39D8FE'
    'components/debug_probe/DAP/Source/SW_DP.c' = '67EB910B3A4ED9B9260C7F2C0F9884E4A97BC101C7C33507EE57D6F32D1C4135'
    'components/debug_probe/DAP/Source/JTAG_DP.c' = '7207EC17A30D246FE2227F3F94D44F1A085C6824A1228C142420E56E7B3E95D1'
    'components/debug_probe/DAP/Source/DAP_vendor.c' = 'E7CE412F217745113C02231FE3CB2D766D05DA3E615DA4F41A575DA2BCE2D82C'
    'components/debug_probe/swd.c' = 'D6F4F2996D38B4AD1076BBE63AF5D8CD650CBB737720C3BEAEE3A9879D565C9B'
}
function Get-LfNormalizedHash([string]$Path) {
    $bytes = [IO.File]::ReadAllBytes($Path)
    $normalized = [IO.MemoryStream]::new()
    $sha256 = [Security.Cryptography.SHA256]::Create()
    try {
        for ($i = 0; $i -lt $bytes.Length; $i++) {
            if ($bytes[$i] -eq 13 -and $i + 1 -lt $bytes.Length -and $bytes[$i + 1] -eq 10) { continue }
            $normalized.WriteByte($bytes[$i])
        }
        return [BitConverter]::ToString($sha256.ComputeHash($normalized.ToArray())).Replace('-', '')
    } finally { $normalized.Dispose(); $sha256.Dispose() }
}
foreach ($entry in $expectedHashes.GetEnumerator()) {
    $actual = Get-LfNormalizedHash (Join-Path $projectRoot $entry.Key)
    if ($actual -ne $entry.Value) { throw "Upstream protocol/transport file changed: $($entry.Key)" }
}
Write-Host 'PASS: five protocol/transport files match the pinned upstream SHA-256 values (CRLF -> LF only)'
