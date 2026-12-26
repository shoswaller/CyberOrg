# Windows PowerShell 5.1+ bootstrap for hosts without Python.
# .\install.ps1 [--offline-dir <release files>] install --client workbuddy
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$release = 'https://github.com/shoswaller/CyberOrg/releases/download/v1.3.0'
$archive = 'CyberOrg-v1.3.0-windows-x64.zip'

$architecture = $env:PROCESSOR_ARCHITEW6432
if (-not $architecture) { $architecture = $env:PROCESSOR_ARCHITECTURE }
if (-not $architecture) { $architecture = [System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture.ToString() }
if ($architecture -notin @('AMD64', 'X64')) { throw 'No native archive for this platform. Follow the Python steps in install.md.' }

$source = $null
$forward = @($args)
if ($args[0] -eq '--offline-dir') {
    if ($args.Count -lt 3 -or -not $args[1]) { throw 'Expected --offline-dir <folder> followed by installer arguments.' }
    $source = (Resolve-Path -LiteralPath $args[1]).ProviderPath
    $forward = $args[2..($args.Count - 1)]
}
if (-not $forward.Count) { throw 'Usage: .\install.ps1 install --client workbuddy|doubao|codex|claude' }

$tempRoot = (Resolve-Path -LiteralPath ([IO.Path]::GetTempPath())).ProviderPath
$leaf = 'CyberOrg-' + [guid]::NewGuid().ToString('N')
$work = Join-Path $tempRoot $leaf
$null = New-Item -Path $work -ItemType Directory
try {
    foreach ($asset in @('SHA256SUMS', $archive)) {
        $local = Join-Path $work $asset
        if ($source) {
            Copy-Item -LiteralPath (Join-Path $source $asset) -Destination $local
        } else {
            Invoke-WebRequest -UseBasicParsing -Uri "$release/$asset" -OutFile $local -TimeoutSec 180
        }
    }
    $file = Join-Path $work $archive
    $pattern = '^([0-9a-fA-F]{64})  ' + [regex]::Escape($archive) + '$'
    $hashes = @(foreach ($line in Get-Content -LiteralPath (Join-Path $work 'SHA256SUMS') -Encoding UTF8) {
        if ($line -cmatch $pattern) { $Matches[1] }
    })
    $algorithm = [Security.Cryptography.SHA256]::Create()
    $stream = [IO.File]::OpenRead($file)
    try {
        $digest = [BitConverter]::ToString($algorithm.ComputeHash($stream)).Replace('-', '')
    } finally {
        $stream.Dispose()
        $algorithm.Dispose()
    }
    if ($hashes.Count -ne 1 -or $digest -ne $hashes[0]) {
        throw "SHA256 verification failed for $archive. The installer was not started."
    }
    $bundle = Join-Path $work 'bundle'
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [IO.Compression.ZipFile]::ExtractToDirectory($file, $bundle)
    & (Join-Path $bundle 'cyber-org.exe') @forward
    $result = $LASTEXITCODE
} finally {
    $actual = (Resolve-Path -LiteralPath $work).ProviderPath
    if ($actual -eq [IO.Path]::GetFullPath((Join-Path $tempRoot $leaf))) {
        Remove-Item -LiteralPath $actual -Recurse -Force
    }
}
exit $result
