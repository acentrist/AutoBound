# PowerShell's bundled compiler loads these sources into this process only.
$AutoBoundRoot = Split-Path -Parent $PSScriptRoot
if (-not ('AutoBound.Player' -as [type])) {
    $sources = 'Data','Lua','Installation','Player'
    $paths = foreach ($source in $sources) { Join-Path $AutoBoundRoot "runtime/$source.cs" }
    Add-Type -LiteralPath $paths
}
$player = [AutoBound.Player]::new($AutoBoundRoot)

function Get-AutoBoundSteam {
    $steamHome = Get-ItemPropertyValue -LiteralPath 'HKCU:\Software\Valve\Steam' -Name SteamPath -ErrorAction SilentlyContinue
    if (!$steamHome) { $steamHome = Join-Path ${env:ProgramFiles(x86)} 'Steam' }
    return Join-Path $steamHome 'steam.exe'
}

function Find-AutoBoundGame([string]$SteamExe, [int]$SteamId) {
    $root = Split-Path -Parent $SteamExe
    $libraries = @($root)
    $index = Join-Path $root 'steamapps\libraryfolders.vdf'
    if (Test-Path -LiteralPath $index -PathType Leaf) {
        foreach ($line in Get-Content -LiteralPath $index) {
            if ($line -match '^\s*"path"\s+"([^"]+)"') { $libraries += $Matches[1].Replace('\\','\') }
        }
    }
    foreach ($library in $libraries) {
        $apps = Join-Path $library 'steamapps'
        $candidate = Join-Path $apps 'common\Slotbound'
        if ((Test-Path -LiteralPath (Join-Path $apps "appmanifest_$SteamId.acf") -PathType Leaf) -and
            (Test-Path -LiteralPath (Join-Path $candidate 'Slotbound.exe') -PathType Leaf)) {
            return $candidate
        }
    }
    throw 'Slotbound was not found in the Steam libraries. Check the installation or specify -GameDir.'
}
