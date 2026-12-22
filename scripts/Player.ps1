# PowerShell's bundled compiler loads these sources into this process only.
$AutoBoundRoot = Split-Path -Parent $PSScriptRoot
if (-not ('AutoBound.Player' -as [type])) {
    $sources = 'Data','Lua','Installation','Player'
    $paths = foreach ($source in $sources) { Join-Path $AutoBoundRoot "runtime/$source.cs" }
    Add-Type -LiteralPath $paths
}
$player = [AutoBound.Player]::new($AutoBoundRoot)
