#requires -Version 7.2
# Compile the scheduled programs without launching Slotbound or staging a DLL.
[CmdletBinding()]
param(
    [string]$GameDir = 'C:\Program Files (x86)\Steam\steamapps\common\Slotbound',
    [string]$OutDir = (Join-Path ([IO.Path]::GetTempPath()) ('AutoBound-Assembly-' + [guid]::NewGuid().ToString('N')))
)
$ErrorActionPreference = 'Stop'
$OutDir = [IO.Path]::GetFullPath($OutDir, (Get-Location).Path)
if (Test-Path -LiteralPath $OutDir) {throw 'Use a new assembly directory.'}
$root = Split-Path -Parent $PSScriptRoot
$runner = Join-Path $PSScriptRoot 'Capture.ps1'

function Test-AutoBoundProgram([string]$Name, [hashtable]$Options, [string]$Digest) {
    $dest = Join-Path $OutDir $Name
    & $runner -GameDir $GameDir -OutDir $dest -AssembleOnly @Options
    $files = Get-Content -LiteralPath (Join-Path $dest 'capture/files.json') -Raw | ConvertFrom-Json -AsHashtable
    $code = Join-Path $dest 'capture/mods/Catalog/observe.lua'
    $hash = (Get-FileHash -LiteralPath $code -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($hash -cne $files['combined.lua'] -or ($Digest -and $hash -cne $Digest)) {
        throw "Assembly fingerprint changed for $Name"
    }
    [pscustomobject]@{Name=$Name; Build=$files.build; SHA256=$hash}
}

foreach ($name in 'evaluation','vanguard','pivot','vanguardpivot') {
    $config = Get-Content -LiteralPath (Join-Path $root "config/$name.json") -Raw | ConvertFrom-Json -AsHashtable
    $options = @{ Study='expedition'; RunSpec=$config.opening; BattleLimit=$config.battle_limit }
    Test-AutoBoundProgram $name $options $config.files['combined.lua']
}
Test-AutoBoundProgram 'endurance' @{Study='expedition'; RunSpec='endurance:6101:1700'; BattleLimit=1000000}
Test-AutoBoundProgram 'practice' @{Study='practice'; PracticeWaves=3; PracticePolicy='endurance'; PracticeSteps=1}
Test-AutoBoundProgram 'atlas' @{Study='atlas'}
