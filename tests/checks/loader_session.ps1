# Exercise interrupted launches using only inert files in the player fixture.
if (!$PWD.Path.Contains('AutoBound (player) ')) { throw 'Expected a player fixture' }
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$env:TEMP = $env:TMP = $PWD.Path
. (Join-Path $env:AUTOBOUND_ROOT 'scripts\Session.ps1')
$game = (New-Item -ItemType Directory -Path '.\Slotbound').FullName
$session = Get-AutoBoundSession $game
$second = Get-AutoBoundSession (Join-Path $game '.')
$running = $false
function Get-Process($Name) {
    if ($Name -eq 'Slotbound' -and $running) { return $true }
}

function Assert-LoaderKept([string]$ExpectedError) {
    $errorText = ''
    try { Complete-AutoBoundSession $second } catch { $errorText = $_.Exception.Message }
    if (!$errorText.Contains($ExpectedError) -or !(Test-Path -LiteralPath $session.Loader)) {
        throw "Expected '$ExpectedError' with loader preserved, got '$errorText'"
    }
}

try {
    # A quick second launch can inherit the first file's creation time on rename.
    foreach ($launch in 1..2) {
        $id = [guid]::NewGuid().ToString('N')
        $stage = Join-Path $session.Cache "play-$id"
        [void][IO.Directory]::CreateDirectory($stage)
        $source = Join-Path $stage 'winmm.dll'
        [IO.File]::WriteAllText($source,'test loader')
        $LovelyDllDigest = (Get-FileHash -LiteralPath $source).Hash
        Install-AutoBoundLoader $session $id
        if ($launch -eq 1) { Complete-AutoBoundSession $session $id }
    }
    if ($session.Receipt -ne $second.Receipt) { throw 'Inconsistent install record' }

    Complete-AutoBoundSession $second ([guid]::NewGuid().ToString('N'))
    if (!(Test-Path -LiteralPath $session.Loader)) { throw 'Another session removed this loader' }
    $running = $true
    Assert-LoaderKept 'Close Slotbound'
    $running = $false

    # A separately installed copy of exactly the same version is still someone else's.
    $original = Join-Path $game 'original.tmp'
    [IO.File]::Move($session.Loader,$original)
    [IO.File]::Copy($source,$session.Loader)
    Assert-LoaderKept 'loader has changed'
    [IO.File]::Move($session.Loader,(Join-Path $game 'replacement.tmp'))
    [IO.File]::Move($original,$session.Loader)
    [IO.File]::WriteAllText($session.Loader,'modified')
    Assert-LoaderKept 'loader has changed'
    [IO.File]::WriteAllText($session.Loader,'test loader')

    # A subsequent checkout can recover the original file after an interruption.
    Complete-AutoBoundSession $second
    foreach ($file in $session.Loader,$stage,$session.Receipt) {
        if (Test-Path -LiteralPath $file) { throw "Cleanup missed $file" }
    }
    [IO.File]::WriteAllText($session.Loader,'test loader')
    Complete-AutoBoundSession $second
    if (!(Test-Path -LiteralPath $session.Loader)) { throw 'Deleted untracked file' }
} finally {
    $session.Lock.Dispose()
    $second.Lock.Dispose()
}
