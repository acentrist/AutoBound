# The foreground launcher and its short-lived cleanup process share one
# installation lock. A second checkout can recover a previous interrupted run.
if (!('AutoBound.LoaderFile' -as [type])) {
    Add-Type -LiteralPath (Join-Path $PSScriptRoot '..\runtime\LoaderFile.cs')
}

function Get-AutoBoundSession([string]$Directory) {
    $root = [IO.Path]::TrimEndingDirectorySeparator([IO.Path]::GetFullPath($Directory))
    $bytes = [Text.Encoding]::UTF8.GetBytes($root.ToUpperInvariant())
    $key = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes))
    $cache = Join-Path ([IO.Path]::GetTempPath()) 'AutoBound'
    [pscustomobject]@{
        Game = $root
        Loader = Join-Path $root 'winmm.dll'
        Cache = $cache
        Receipt = Join-Path $cache "loader-$key.json"
        Lock = [Threading.Mutex]::new($false,"Local\AutoBound-$key")
    }
}

function Enter-AutoBoundSession($Session, [int]$Timeout = 0) {
    try { return $Session.Lock.WaitOne($Timeout) }
    catch [Threading.AbandonedMutexException] { return $true }
}

function Install-AutoBoundLoader($Session, [guid]$Id) {
    $name = $Id.ToString('N')
    $run = Join-Path $Session.Cache "play-$name"
    $candidate = Join-Path $Session.Game "AutoBound-$name.tmp"
    # Record the ID before publishing winmm.dll. Renaming on the same
    # volume preserves the ID and never overwrites a pre-existing loader.
    [IO.File]::Copy((Join-Path $run 'winmm.dll'),$candidate,$false)
    try {
        $owner = @{ id=$name; file=[AutoBound.LoaderFile]::Identity($candidate); game=$Session.Game }
        if ((Get-FileHash -LiteralPath $candidate).Hash -ne $LovelyDllDigest) { throw 'Unexpected Lovely DLL' }
        $temp = Join-Path $run 'loader.tmp'
        [IO.File]::WriteAllText($temp,($owner | ConvertTo-Json -Compress))
        [IO.File]::Move($temp,$Session.Receipt,$false)
        [IO.File]::Move($candidate,$Session.Loader,$false)
    } finally {
        if (Test-Path -LiteralPath $candidate -PathType Leaf) { Remove-Item -LiteralPath $candidate }
    }
}

function Complete-AutoBoundSession($Session, [string]$ExpectedId) {
    if (!(Test-Path -LiteralPath $Session.Receipt -PathType Leaf)) { return }
    $owner = Get-Content -LiteralPath $Session.Receipt -Raw | ConvertFrom-Json
    if ($owner.id -isnot [string] -or $owner.id -cnotmatch '^[a-f0-9]{32}$' -or
        $owner.file -isnot [string] -or $owner.game -isnot [string] -or $owner.game -ne $Session.Game) {
        throw 'Unrecognized AutoBound loader record.'
    }
    if ($ExpectedId -and $owner.id -ne $ExpectedId) { return }
    $candidate = Join-Path $Session.Game "AutoBound-$($owner.id).tmp"
    foreach ($file in $candidate,$Session.Loader) {
        if (!(Test-Path -LiteralPath $file)) { continue }
        if (Get-Process -Name Slotbound -ErrorAction SilentlyContinue) { throw 'Close Slotbound before cleanup.' }
        if (![AutoBound.LoaderFile]::RemoveIfOwned($file, $owner.file, $LovelyDllDigest)) {
            throw "The loader has changed. No replacement was removed. Check $file"
        }
    }
    Remove-AutoBoundStage $Session.Cache $owner.id
    Remove-Item -LiteralPath $Session.Receipt
}

function Remove-AutoBoundStage([string]$Cache,[string]$Id) {
    if ($Id -cnotmatch '^[a-f0-9]{32}$') { throw 'Unexpected temporary session ID' }
    $owned = [IO.Path]::GetFullPath((Join-Path $cache "play-$id"))
    if (Test-Path -LiteralPath $owned -PathType Container) {
        $stage = Get-Item -LiteralPath $owned
        if ($stage.FullName -ne $owned -or $stage.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw 'Unexpected temporary directory. Cleanup stopped.'
        }
        # Lovely 0.10.0 writes the original and patched LÖVE boot files.
        $folders = 'mods','mods\AutoBound','mods\lovely','mods\lovely\log',
                   'mods\lovely\dump','mods\lovely\dump\love','mods\lovely\game-dump','mods\lovely\game-dump\love'
        foreach ($child in $folders) {
            $path = Join-Path $owned $child
            if ((Test-Path -LiteralPath $path) -and ((Get-Item -LiteralPath $path).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
                throw "Unexpected link in staging area. Check $path"
            }
        }
        $files = 'winmm.dll','lovely-download.tmp','loader.tmp','mods\AutoBound\watch.lua','mods\AutoBound\lovely.toml',
                 'mods\lovely\dump\love\boot.lua','mods\lovely\dump\love\boot.lua.json','mods\lovely\game-dump\love\boot.lua'
        foreach ($item in $files) {
            $file = Join-Path $owned $item
            if (Test-Path -LiteralPath $file -PathType Leaf) { Remove-Item -LiteralPath $file }
        }
        $logs = Join-Path $owned 'mods\lovely\log'
        if (Test-Path -LiteralPath $logs -PathType Container) {
            foreach ($log in Get-ChildItem -LiteralPath $logs -File -Filter '*.log') {
                Remove-Item -LiteralPath $log.FullName
            }
        }
        [Array]::Reverse($folders)
        foreach ($child in ($folders + '.')) {
            $folder = [IO.Path]::GetFullPath((Join-Path $owned $child))
            if ((Test-Path -LiteralPath $folder -PathType Container) -and !(Get-ChildItem -LiteralPath $folder -Force)) {
                [IO.Directory]::Delete($folder, $false)
            }
        }
    }
}
