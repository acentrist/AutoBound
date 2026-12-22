# Capture enumerates the sources used by the research harness. Watch assembles its own Lua in Python.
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
