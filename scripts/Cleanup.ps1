# One hidden process per launch. It owns no game inputs or save operations.
# It can outlive the terminal, but never waits beyond this game's exit.
#requires -Version 7.2
param(
    [Parameter(Mandatory)][string]$GameDir,
    [Parameter(Mandatory)][guid]$SessionId
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
. (Join-Path $PSScriptRoot 'Lovely.ps1')
. (Join-Path $PSScriptRoot 'Session.ps1')
$session = Get-AutoBoundSession $GameDir
$locked = $false
try {
    $locked = Enter-AutoBoundSession $session -Timeout -1
    if (!(Test-Path -LiteralPath $session.Receipt -PathType Leaf)) { return }
    $id = $SessionId.ToString('N')
    $owner = Get-Content -LiteralPath $session.Receipt -Raw | ConvertFrom-Json
    if ($owner.id -ne $id) { return }
    foreach ($game in Get-Process -Name Slotbound -ErrorAction SilentlyContinue) {
        if ($game.Path -ne (Join-Path $session.Game 'Slotbound.exe')) { return }
        $game.WaitForExit()
    }
    Complete-AutoBoundSession $session $id
} finally {
    if ($locked) { $session.Lock.ReleaseMutex() }
    $session.Lock.Dispose()
}
