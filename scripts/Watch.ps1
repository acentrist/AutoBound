#requires -Version 7.2
[CmdletBinding(PositionalBinding=$false)]
param(
    [ValidateRange(0,9999)][int]$Waves = 0,
    [string]$GameDir,
    [string]$SteamExe,
    [string]$LovelyZip,
    [string]$RunDir,
    [switch]$Resume,
    [switch]$SkipStand,
    [switch]$NoPointer,
    [switch]$AssembleOnly
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

function Assert-SlotboundClosed {
    if (Get-Process -Name Slotbound -ErrorAction SilentlyContinue) {
        $command = if ($Resume) { 'Resume.cmd' } else { 'AutoBound.cmd' }
        [Console]::Error.WriteLine("Slotbound is already running. Close it, then run $command again.")
        [Console]::Error.WriteLine("AutoBound launches Slotbound through Steam so Lovely can load at startup.")
        exit 1
    }
}
if (!$AssembleOnly) {
    if ($PSBoundParameters.ContainsKey('RunDir')) { throw '-RunDir is only available with -AssembleOnly.' }
    Assert-SlotboundClosed
}

. (Join-Path $PSScriptRoot 'Player.ps1')
if (!$SteamExe) {
    $steamHome = Get-ItemPropertyValue -LiteralPath 'HKCU:\Software\Valve\Steam' -Name SteamPath -ErrorAction SilentlyContinue
    if (!$steamHome) { $steamHome = Join-Path ${env:ProgramFiles(x86)} 'Steam' }
    $SteamExe = Join-Path $steamHome 'steam.exe'
}
if (!$GameDir) {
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
        if ((Test-Path -LiteralPath (Join-Path $apps "appmanifest_$($player.SteamId).acf") -PathType Leaf) -and
            (Test-Path -LiteralPath (Join-Path $candidate 'Slotbound.exe') -PathType Leaf)) {
            $GameDir = $candidate
            break
        }
    }
    if (!$GameDir) { throw 'Slotbound was not found in the Steam libraries. Check the installation or specify -GameDir.' }
}
$GameDir = (Resolve-Path -LiteralPath $GameDir).Path
$gameExe = Join-Path $GameDir 'Slotbound.exe'
$loader = Join-Path $GameDir 'winmm.dll'
$id = [guid]::NewGuid().ToString('N')
$cache = Join-Path ([IO.Path]::GetTempPath()) 'AutoBound'
if (!$RunDir) { $RunDir = Join-Path $cache "play-$id" }
$RunDir = [IO.Path]::GetFullPath($RunDir, (Get-Location).Path)
$channel = ''
if (!$AssembleOnly) {
    if (Test-Path -LiteralPath $loader) {
        throw "An existing loader is present. Nothing was overwritten. Check $loader"
    }
    if (!(Test-Path -LiteralPath $SteamExe -PathType Leaf) -or !(Get-Process -Name steam -ErrorAction SilentlyContinue)) {
        throw 'Start Steam first.'
    }
    $channel = $id
}
$player.Assemble($GameDir, $RunDir, $Waves, !$NoPointer, [bool]$Resume, [bool]$SkipStand, $channel)
if ($player.InstalledBuild -ne $player.Build) {
    Write-Warning (("Slotbound build {0} is newer than catalog {1}. Continuing with runtime checks. " +
                   "An incompatible screen, save or transaction will stop this run.") -f $player.InstalledBuild, $player.Build)
}
if ($AssembleOnly) {
    Write-Host "Assembly folder  $RunDir"
    return
}

. (Join-Path $PSScriptRoot 'Lovely.ps1')
$added = $false
$launched = $null
$pipe = $reader = $null
$mods = Join-Path $RunDir 'mods'
$localLoader = Join-Path $RunDir 'winmm.dll'
try {
    if (!$LovelyZip) {
        $LovelyZip = Join-Path $cache "lovely-$LovelyVersion.zip"
        if (!(Test-Path -LiteralPath $LovelyZip)) {
            Write-Host "Downloading the pinned Lovely $LovelyVersion release."
            $download = Join-Path $RunDir 'lovely-download.tmp'
            Invoke-WebRequest -Uri $LovelyArchiveUrl -OutFile $download -TimeoutSec 90
            if ((Get-FileHash -LiteralPath $download).Hash -ne $LovelyZipDigest) { throw 'Unknown Lovely download' }
            [IO.File]::Move($download,$LovelyZip,$false)
        }
    }
    Expand-AutoBoundLovely -ZipPath $LovelyZip -Destination $localLoader

    # Connect before launch. The pipe carries display text only and accepts one local user.
    $flags = [IO.Pipes.PipeOptions]::Asynchronous -bor [IO.Pipes.PipeOptions]::CurrentUserOnly
    $pipe = [IO.Pipes.NamedPipeServerStream]::new($channel, 'In', 1, 'Byte', $flags, 65536, 0)
    $connected = $pipe.WaitForConnectionAsync()
    Assert-SlotboundClosed
    [IO.File]::Copy($localLoader,$loader,$false)
    $added = $true
    $since = Get-Date
    if ($Resume) { Write-Host 'Opening your Stage 1 Endless save.' }
    else { Write-Host 'Starting a new Stage 1 Endless run. This can replace your current save.' }
    Write-Host 'Slotbound handles saves, achievements and leaderboards.'
    if (!$Resume) {
        if ($SkipStand) { Write-Host 'Skipping the opening Stone stand.' }
        else { Write-Host 'Stone purchases use Originite from your profile.' }
    }
    Write-Host 'Hover to inspect. You can change battle speed. Press F8 in Slotbound to take control.'
    Write-Host 'Keep this window open until you close Slotbound.'
    Start-Process -FilePath $SteamExe -WindowStyle Hidden -ArgumentList @('-applaunch',[string]$player.SteamId,'--disable-console','--mod-dir',('"'+$mods+'"'))

    $lastProgress = [Diagnostics.Stopwatch]::StartNew()
    $pollMs = 250
    $titleTimeoutSeconds = 90
    $progressTimeoutSeconds = 300
    $stopped = $false
    $blocked = $false
    while (!$stopped) {
        Start-Sleep -Milliseconds $pollMs
        if (!$launched) {
            $candidates = @(Get-Process -Name Slotbound -ErrorAction SilentlyContinue)
            if ($candidates.Count -gt 1) { throw 'Multiple game processes. No process was selected.' }
            if ($candidates.Count -eq 1) {
                $candidate = $candidates[0]
                if ($candidate.Path -ne $gameExe -or $candidate.StartTime -lt $since) { throw 'Unexpected game launch' }
                $launched = $candidate
            }
        }
        if (!$reader -and $connected.IsCompleted) {
            [void]$connected.GetAwaiter().GetResult()
            $reader = [IO.StreamReader]::new($pipe)
            $line = $reader.ReadLineAsync()
        }
        while ($reader -and $line.IsCompleted) {
            $message = $line.GetAwaiter().GetResult()
            if ($null -eq $message) {
                if ($launched -and !$launched.HasExited) { Write-Host 'The progress connection closed.' }
                $stopped = $true
                break
            }
            $lastProgress.Restart()
            Write-Host $message
            if ($message.StartsWith('Stopped (')) {
                $blocked = $message.StartsWith('Stopped (blocked)')
                $stopped = $true
                break
            }
            $line = $reader.ReadLineAsync()
        }
        if ($launched -and $launched.HasExited) {
            if (!$reader) { throw 'Slotbound closed before AutoBound connected.' }
            break
        }
        if (!$reader -and (Get-Date) -gt $since.AddSeconds($titleTimeoutSeconds)) {
            throw 'Timed out waiting for Slotbound to load AutoBound.'
        }
        if ($lastProgress.Elapsed.TotalSeconds -gt $progressTimeoutSeconds) {
            throw 'No progress for five minutes. Disconnecting AutoBound.'
        }
    }
} finally {
    if ($reader) { $reader.Dispose() }
    if ($pipe) { $pipe.Dispose() }
    # Leave the native result screen, save timing and shutdown to the game.
    if ($launched -and !$launched.HasExited) {
        Write-Host 'Close Slotbound normally when ready. AutoBound will then remove the temporary loader.'
        $launched.WaitForExit()
    }
    if ($added -and (Test-Path -LiteralPath $loader)) {
        if ((Get-Process -Name Slotbound -ErrorAction SilentlyContinue) -or (Get-FileHash -LiteralPath $loader).Hash -ne $LovelyDllDigest) {
            throw "Could not remove the temporary loader safely. Close Slotbound and inspect $loader before the next launch."
        }
        Remove-Item -LiteralPath $loader
    }
    # Only this invocation's freshly assembled temporary directory is eligible.
    $owned = [IO.Path]::GetFullPath((Join-Path $cache "play-$id"))
    if (Test-Path -LiteralPath $RunDir -PathType Container) {
        $stage = Get-Item -LiteralPath $RunDir
        if ($stage.FullName -ne $owned -or $stage.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw 'Unexpected temporary directory. Cleanup stopped.'
        }
        # Lovely 0.10.0 writes the original and patched LÖVE boot files.
        $folders = 'mods','mods\AutoBound','mods\lovely','mods\lovely\log',
                   'mods\lovely\dump','mods\lovely\dump\love','mods\lovely\game-dump','mods\lovely\game-dump\love'
        foreach ($child in $folders) {
            $path = Join-Path $owned $child
            if ((Test-Path -LiteralPath $path) -and ((Get-Item -LiteralPath $path).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
                throw "Unexpected link in staging area. Check $path"
            }
        }
        $files = 'winmm.dll','lovely-download.tmp','mods\AutoBound\watch.lua','mods\AutoBound\lovely.toml',
                 'mods\lovely\dump\love\boot.lua','mods\lovely\dump\love\boot.lua.json','mods\lovely\game-dump\love\boot.lua'
        foreach ($item in $files) {
            $file = Join-Path $owned $item
            if (Test-Path -LiteralPath $file -PathType Leaf) { Remove-Item -LiteralPath $file }
        }
        $logs = Join-Path $owned 'mods\lovely\log'
        if (Test-Path -LiteralPath $logs -PathType Container) {
            foreach ($log in Get-ChildItem -LiteralPath $logs -File -Filter '*.log') {
                Remove-Item -LiteralPath $log.FullName
            }
        }
        [Array]::Reverse($folders)
        foreach ($child in ($folders + '.')) {
            $folder = [IO.Path]::GetFullPath((Join-Path $owned $child))
            if ((Test-Path -LiteralPath $folder -PathType Container) -and !(Get-ChildItem -LiteralPath $folder -Force)) {
                [IO.Directory]::Delete($folder, $false)
            }
        }
    }
}
Write-Host 'Temporary loader removed.'
if ($blocked) { exit 1 }
