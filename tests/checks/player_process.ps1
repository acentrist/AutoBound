# Execute the launcher in the test directory with an inert file in place of
# Steam and a simulated process. Never pass an installed game folder here.
if (!$watch -or !$PWD.Path.Contains('AutoBound (player) ') -or (Test-Path -LiteralPath '.\Watch.ps1')) {
    throw 'Expected a fresh player fixture'
}
$env:TEMP = $env:TMP = $PWD.Path
$game = (Resolve-Path -LiteralPath '.\steamapps\common\Slotbound').Path
$steam = Join-Path $PWD.Path 'steam.fixture'
[IO.File]::WriteAllText($steam,'fixture')
Copy-Item -LiteralPath $watch -Destination '.\Watch.ps1'
Set-Content -LiteralPath '.\Player.ps1' -Value '. (Join-Path $env:AUTOBOUND_ROOT "scripts\Player.ps1")'
@'
$LovelyDllDigest = (Get-FileHash -LiteralPath $steam).Hash
function Expand-AutoBoundLovely($ZipPath,$Destination) {
    [IO.File]::Copy($ZipPath,$Destination,$false)
}
'@ | Set-Content -LiteralPath '.\Lovely.ps1'

$process = [pscustomobject]@{ Path=(Join-Path $game 'Slotbound.exe'); HasExited=$false; StartTime=$null }
$process | Add-Member -MemberType ScriptMethod -Name WaitForExit -Value { $this.HasExited=$true }
function Get-Process($Name) {
    if ($Name -eq 'steam') { return $true }
    if ($Name -eq 'Slotbound' -and $process.StartTime -and !$process.HasExited) { return $process }
}
function Start-Process($FilePath,$WindowStyle,$ArgumentList) {
    if ($FilePath -ne $steam -or $process.StartTime) { throw 'Unexpected launch' }
    $process.StartTime = Get-Date
    $mods = $ArgumentList[-1].Trim('"')
    $source = Join-Path $mods 'AutoBound\watch.lua'
    if (!(Test-Path -LiteralPath $source)) { throw 'Missing adapter' }
    [IO.File]::WriteAllText((Join-Path $PWD.Path 'ready'),$source)
}
& .\Watch.ps1 -GameDir $game -SteamExe $steam -LovelyZip $steam -Waves 2 -Resume:([bool]$resume)
$code = $LASTEXITCODE
if (!$process.HasExited -or (Test-Path -LiteralPath (Join-Path $game 'winmm.dll'))) {
    throw 'Expected normal exit and loader cleanup'
}
if ($resume -and $code -ne 1) { throw 'Expected a missing save to stop the player' }
exit $code
