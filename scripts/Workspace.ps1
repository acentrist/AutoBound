# Shared script entry points and the stable source names used in capture manifests.
$AutoBoundRoot = Split-Path -Parent $PSScriptRoot
$AutoBoundCli = Join-Path $AutoBoundRoot 'ab.py'
$python = (Get-Command python.exe -CommandType Application | Select-Object -First 1).Source
& $python -c 'import sys; sys.exit(0 if sys.version_info>=(3,11) else 1)'
if ($LASTEXITCODE) {throw 'Python 3.11+ is required'}
$sourceIndex = & $python -B -X utf8 $AutoBoundCli lua-sources
if ($LASTEXITCODE) {throw 'Cannot index the local Lua sources.'}
$AutoBoundSources = $sourceIndex | ConvertFrom-Json -AsHashtable

function Get-AutoBoundSource([string]$Name) {
    $key = $Name.Replace('\','/')
    if (!$AutoBoundSources.ContainsKey($key)) { throw "Unknown source $key" }
    return $AutoBoundSources[$key]
}

function Get-AutoBoundLua([string]$Group) {
    $names = @($AutoBoundSources.Keys | Where-Object { $_ -clike "$Group/*.lua" } | Sort-Object)
    if (!$names.Count) { throw "No Lua sources in $Group" }
    foreach ($key in $names) {
        Get-Item -LiteralPath $AutoBoundSources[$key]
    }
}
