# Pin both the transport archive and the single file used by the two launchers.
$LovelyVersion = '0.10.0'
$LovelyZipDigest = '7f481f984ab8ee633c90ce18220c88a2da8f93ca86b6c3e3ff70a725c05807ab'
$LovelyDllDigest = '6f707d32ff022f155584340bfb19cd93205cb47234e8bec80ccfc747222dfea2'
$LovelyArchiveUrl = "https://github.com/ethangreen-dev/lovely-injector/releases/download/v$LovelyVersion/lovely-x86_64-pc-windows-msvc.zip"

function Expand-AutoBoundLovely([string]$ZipPath, [string]$Destination) {
    if ((Get-FileHash -LiteralPath $ZipPath -Algorithm SHA256).Hash -ne $LovelyZipDigest) {
        throw 'Unexpected Lovely archive'
    }
    $archive = [IO.Compression.ZipFile]::OpenRead((Resolve-Path -LiteralPath $ZipPath).Path)
    try {
        [IO.Compression.ZipFileExtensions]::ExtractToFile($archive.GetEntry('winmm.dll'), $Destination, $false)
    } finally {
        $archive.Dispose()
    }
    if ((Get-FileHash -LiteralPath $Destination -Algorithm SHA256).Hash -ne $LovelyDllDigest) {
        throw 'Unexpected Lovely DLL'
    }
}
