# Run the real launcher and cleanup process against an inert library only.
if (!$watch -or !$PWD.Path.Contains('AutoBound (player) ') -or (Test-Path -LiteralPath '.\Watch.ps1')) {
    throw 'Expected a fresh player fixture'
}
$env:TEMP = $env:TMP = $PWD.Path
$game = (Resolve-Path -LiteralPath '.\steamapps\common\Slotbound').Path
$steam = Join-Path $PWD.Path 'steam.fixture'
[IO.File]::WriteAllText($steam,'fixture')
Copy-Item -LiteralPath $watch -Destination '.\Watch.ps1'
Copy-Item -LiteralPath (Join-Path $env:AUTOBOUND_ROOT 'scripts\Cleanup.ps1') -Destination '.\Cleanup.ps1'
foreach ($script in 'Player','Session','Console') {
    Set-Content -LiteralPath ".\$script.ps1" -Value ('. (Join-Path $env:AUTOBOUND_ROOT "scripts\' + $script + '.ps1")')
}
@'
$LovelyDllDigest = (Get-FileHash -LiteralPath (Join-Path $PSScriptRoot 'steam.fixture')).Hash
function Expand-AutoBoundLovely($ZipPath,$Destination) {
    [IO.File]::Copy($ZipPath,$Destination,$false)
}
function Get-Process($Name) {
    if ($Name -eq 'steam') { return $true }
    $signal = Join-Path $PSScriptRoot 'running'
    # The fake game can exit between checking the marker and reading its timestamp.
    $running = Get-Item -LiteralPath $signal -ErrorAction SilentlyContinue
    if ($Name -eq 'Slotbound' -and $running) {
        $process = [pscustomobject]@{
            Path=Join-Path $PSScriptRoot 'steamapps\common\Slotbound\Slotbound.exe'
            HasExited=$false
            StartTime=$running.CreationTime
            Signal=$signal
        }
        $process | Add-Member -MemberType ScriptMethod -Name WaitForExit -Value {
            $limit=(Get-Date).AddSeconds(60)
            while ((Test-Path -LiteralPath $this.Signal) -and (Get-Date) -lt $limit) {
                Start-Sleep -Milliseconds 50
            }
        }
        return $process
    }
}
'@ | Set-Content -LiteralPath '.\Lovely.ps1'

function Start-Process($FilePath,$WindowStyle,$ArgumentList,$WorkingDirectory) {
    if ($FilePath -eq (Join-Path $PSHOME 'pwsh.exe') -and $WindowStyle -eq 'Hidden' -and
        $ArgumentList[4].Trim('"') -eq (Join-Path $PWD.Path 'Cleanup.ps1')) {
        $worker = Microsoft.PowerShell.Management\Start-Process -FilePath $FilePath -WindowStyle Hidden -WorkingDirectory $WorkingDirectory -ArgumentList $ArgumentList -PassThru
        [IO.File]::WriteAllText((Join-Path $PWD.Path 'worker'),$worker.Id)
        return
    }
    if ($FilePath -ne $steam -or (Test-Path -LiteralPath '.\running')) { throw 'Unexpected launch' }
    $mods = $ArgumentList[-1].Trim('"')
    $source = Join-Path $mods 'AutoBound\watch.lua'
    if (!(Test-Path -LiteralPath $source)) { throw 'Missing adapter' }
    [IO.File]::WriteAllText((Join-Path $PWD.Path 'running'),'fixture')
    [IO.File]::WriteAllText((Join-Path $PWD.Path 'ready'),$source)
}
# The first closed-game check runs before the launcher loads Lovely.
. .\Lovely.ps1
$options = @{}
if ($null -ne $speed) {
    $options.Speed = $true
    if ($speed -ne 'max') { $options.Multiplier = $speed }
}
& .\Watch.ps1 -GameDir $game -SteamExe $steam -LovelyZip $steam -Waves 2 -Resume:([bool]$resume) @options
exit $LASTEXITCODE
