# PowerShell's bundled compiler loads these sources into this process only.
$AutoBoundRoot = Split-Path -Parent $PSScriptRoot
if (-not ('AutoBound.Player' -as [type])) {
    $sources = 'Data','Lua','Installation','Checkpoint','Player','Journal','Actions',
               'Menus','Reels','Transfers','LegacyGroup','Reports','Formation'
    $paths = foreach ($source in $sources) { Join-Path $AutoBoundRoot "runtime/$source.cs" }
    Add-Type -LiteralPath $paths
}
$player = [AutoBound.Player]::new($AutoBoundRoot)
