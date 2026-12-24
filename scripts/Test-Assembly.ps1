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
Test-AutoBoundProgram 'scaling' @{Study='scaling'}

# The ordinary-input version is assembled by its own entry point. Recheck
# its provenance here so this test also covers execution outside the repo.
$watch = Join-Path $OutDir 'watch'
& (Join-Path $PSScriptRoot 'Watch.ps1') -GameDir $GameDir -RunDir $watch -Waves 3 -AssembleOnly
$manifest = Get-Content -LiteralPath (Join-Path $watch 'manifest.json') -Raw | ConvertFrom-Json -AsHashtable
$code = Join-Path $watch 'mods/AutoBound/watch.lua'
$patch = Join-Path $watch 'mods/AutoBound/lovely.toml'
$digest = (Get-FileHash -LiteralPath $code).Hash.ToLowerInvariant()
$patchDigest = (Get-FileHash -LiteralPath $patch).Hash.ToLowerInvariant()
if ($digest -cne $manifest.program -or $patchDigest -cne $manifest.patch -or
    $manifest.mode -cne 'watch' -or $manifest.options.waves -ne 3 -or
    $manifest.options.speed -ne 1 -or !$manifest.options.fast -or $manifest.options.resume -or $manifest.options.ContainsKey('pipe') -or
    !$manifest.files.ContainsKey('Watch/01_session.lua') -or
    !$manifest.files.ContainsKey('Watch/02_events.lua') -or
    !$manifest.files.ContainsKey('Watch/04_input.lua') -or
    !$manifest.files.ContainsKey('Watch/05_pointer.lua') -or
    !$manifest.files.ContainsKey('Watch/07_resume.lua') -or
    !$manifest.files.ContainsKey('Watch/08_manual.lua') -or
    !$manifest.files.ContainsKey('Watch/48_separate.lua') -or
    !$manifest.files.ContainsKey('Watch/80_clock.lua') -or
    ($manifest.files.Keys -match '^Watch/\d+_(journal|guard|checkpoint|continuation|layout)\.lua$|^Replay/') -or
    $manifest.options.absorption -cne 'individual' -or $manifest.options.ContainsKey('bulk') -or
    ($manifest.files.Keys -match 'hold\.lua$|hold_evidence\.lua$') -or
    ($manifest.files.Keys -match '^(Practice|Lab|Clock|Sprint)/|^Expedition/24_hammer\.lua$') -or
    (Get-ChildItem -LiteralPath $watch -Filter '*.dll' -Recurse -File)) {
    throw 'Unexpected watch program or payload.'
}
[pscustomobject]@{Name='watch'; Build=$manifest.options.build; SHA256=$digest}

$single = Join-Path $OutDir 'resume'
& (Join-Path $PSScriptRoot 'Watch.ps1') -GameDir $GameDir -RunDir $single -Waves 3 -AssembleOnly -Resume -Normal
$options = Get-Content -LiteralPath (Join-Path $single 'manifest.json') -Raw | ConvertFrom-Json -AsHashtable
if (!$options.options.resume -or $options.options.fast -or $options.options.speed -ne 1 -or $options.options.absorption -ne 'individual' -or
    $options.program -eq $digest -or $options.options.waves -ne 3 -or
    $options.program -ne (Get-FileHash -LiteralPath (Join-Path $single 'mods/AutoBound/watch.lua')).Hash) {
    throw 'Unexpected resume setting.'
}
[pscustomobject]@{Name='resume'; Build=$options.options.build; SHA256=$options.program}
