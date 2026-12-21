#requires -Version 7.2
# Preserve versioned inputs and emit a new roster. A new build never activates itself.
[CmdletBinding()]
param(
    [string]$GameDir = 'C:\Program Files (x86)\Steam\steamapps\common\Slotbound',
    [string]$SteamExe = 'C:\Program Files (x86)\Steam\steam.exe',
    [string]$LovelyZip,
    [string]$OutDir = (Join-Path ([IO.Path]::GetTempPath()) ('AutoBound-Refresh-'+[guid]::NewGuid().ToString('N'))),
    [ValidateRange(30,1800)][int]$TimeoutSeconds=300
)
$ErrorActionPreference='Stop'
if (Test-Path -LiteralPath $OutDir) {throw 'Choose a new working directory.'}
$dest=[IO.Path]::GetFullPath($OutDir,(Get-Location).Path)
$common=@{GameDir=$GameDir;SteamExe=$SteamExe;TimeoutSeconds=$TimeoutSeconds}
if ($LovelyZip) {$common['LovelyZip']=$LovelyZip}
$runner=Join-Path $PSScriptRoot 'Capture.ps1'
$game=(Resolve-Path -LiteralPath $GameDir).Path
$acf=Join-Path (Split-Path (Split-Path $game -Parent) -Parent) 'appmanifest_4459590.acf'
if ((Get-Content -LiteralPath $acf -Raw) -notmatch '"buildid"\s+"([0-9]+)"') {throw 'Unknown Steam build.'}
$build=$Matches[1]
$known=$false
$hashes=@{}
foreach ($name in 'Slotbound.exe','Slotbound.dat','love.dll','lua51.dll') {
    $hashes[$name]=(Get-FileHash -LiteralPath (Join-Path $game $name) -Algorithm SHA256).Hash
}
foreach ($folder in Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot 'output') -Filter "build-$build-*" -Directory) {
    $manifest=Get-Content -Raw -LiteralPath (Join-Path $folder.FullName 'manifest.json') | ConvertFrom-Json -AsHashtable
    $same=$true
    foreach ($name in $hashes.Keys) {
        if ($manifest.files[$name] -ne $hashes[$name]) {$same=$false}
    }
    if ($same) {$known=$true;break}
}
if (!$known) {& $runner @common}
& $runner @common -Study atlas -OutDir $dest
$python=(Get-Command python.exe -CommandType Application | Select-Object -First 1).Source
& $python -B -X utf8 (Join-Path $PSScriptRoot 'atlas.py') $dest --archive
if ($LASTEXITCODE) {throw "Keep this capture for review: $dest"}
