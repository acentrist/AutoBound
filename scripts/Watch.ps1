#requires -Version 7.2
[CmdletBinding(PositionalBinding=$false)]
param(
    [ValidateRange(0,9999)][int]$Waves = 0,
    [ValidateRange(1,1000)][int]$Speed = 1,
    [string]$GameDir,
    [string]$SteamExe,
    [string]$LovelyZip,
    [string]$RunDir,
    [switch]$Fast,
    [switch]$Normal,
    [switch]$Resume,
    [switch]$SkipStand,
    [switch]$AssembleOnly
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

if ($Fast -and $Normal) { throw 'Choose either -Fast or -Normal.' }
if ($Normal -and $Speed -ne 1) { throw '-Normal uses the in-game speed.' }
# Preserve the original -Speed 1 alias for -Normal. Both input modes now
# run on the native clock unless an accelerated target is explicitly requested.
$fastControls = !$Normal -and ($Fast -or !$PSBoundParameters.ContainsKey('Speed') -or $Speed -gt 1)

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
$session = $null
$locked = $assembled = $installed = $cancelled = $blocked = $false
$keyboard = $false
$pipe = $reader = $launched = $null
try {
    $channel = ''
    if (!$AssembleOnly) {
        . (Join-Path $PSScriptRoot 'Lovely.ps1')
        . (Join-Path $PSScriptRoot 'Session.ps1')
        $session = Get-AutoBoundSession $GameDir
        $locked = Enter-AutoBoundSession $session -Timeout 1000
        if (!$locked) {
            [Console]::Error.WriteLine('Another AutoBound launcher is using Slotbound. Wait for it to finish.')
            exit 1
        }
        Assert-SlotboundClosed
        if (Test-Path -LiteralPath $session.Receipt) {
            Complete-AutoBoundSession $session
            Write-Host 'Cleaned up an interrupted AutoBound launch.'
        }
        if (Test-Path -LiteralPath $loader) {
            [Console]::Error.WriteLine("A different loader is already installed. AutoBound left it in place.")
            [Console]::Error.WriteLine("Check $loader before starting AutoBound.")
            exit 1
        }
        if (!(Test-Path -LiteralPath $SteamExe -PathType Leaf) -or !(Get-Process -Name steam -ErrorAction SilentlyContinue)) {
            throw 'Start Steam first.'
        }
        $channel = $id
    }
    $player.Assemble($GameDir, $RunDir, $Waves, $Speed, $fastControls, [bool]$Resume, [bool]$SkipStand, $channel)
    if ($player.InstalledBuild -ne $player.Build) {
        Write-Warning (("Slotbound build {0} is newer than catalog {1}. Continuing with runtime checks. " +
                       "An incompatible screen, save or transaction will stop this run.") -f $player.InstalledBuild, $player.Build)
    }
    if ($AssembleOnly) {
        Write-Host "Assembly folder  $RunDir"
        return
    }
    $assembled = $true
    $mods = Join-Path $RunDir 'mods'
    $localLoader = Join-Path $RunDir 'winmm.dll'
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
    # Start cleanup before publishing the loader. It waits on the launcher's
    # mutex even if the terminal disappears without running our finally block.
    $cleanup = Join-Path $PSScriptRoot 'Cleanup.ps1'
    Start-Process -FilePath (Join-Path $PSHOME 'pwsh.exe') -WorkingDirectory $PSHOME -WindowStyle Hidden -ArgumentList @(
        '-NoLogo','-NoProfile','-NonInteractive','-File',('"'+$cleanup+'"'),'-GameDir',('"'+$GameDir+'"'),'-SessionId',$id)
    Install-AutoBoundLoader $session $id
    $installed = $true
    if (![Console]::IsInputRedirected) {
        $originalMode = [Console]::TreatControlCAsInput
        [Console]::TreatControlCAsInput = $true
        $keyboard = $true
    }
    $since = Get-Date
    if ($Resume) { Write-Host 'Opening your Stage 1 Endless save.' }
    else { Write-Host 'Starting a new Stage 1 Endless run. If prompted, click Yes to replace your save or No to cancel.' }
    Write-Host 'Slotbound handles saves, achievements and leaderboards.'
    if (!$Resume) {
        if ($SkipStand) { Write-Host 'Skipping the opening Stone stand.' }
        else { Write-Host 'On a new run, Stone purchases use Originite from your profile.' }
    }
    if ($Speed -gt 1) {
        Write-Warning "Accelerated game clock ($($Speed)x target). Runs can end as Not ranked. Omit -Speed to keep the game clock."
    }
    elseif ($fastControls) { Write-Host 'Fast mode. Quick controls and the selected in-game battle speed.' }
    else { Write-Host 'Normal mode. Showing the in-game cursor and using the selected battle speed.' }
    Write-Host 'In Slotbound, press F8 for manual control or F9 to resume AutoBound.'
    Write-Host 'Press Ctrl+C or Q here to stop AutoBound and leave Slotbound open.'
    Start-Process -FilePath $SteamExe -WindowStyle Hidden -ArgumentList @('-applaunch',[string]$player.SteamId,'--disable-console','--mod-dir',('"'+$mods+'"'))

    $lastProgress = [Diagnostics.Stopwatch]::StartNew()
    $pollMs = 250
    $titleTimeoutSeconds = 90
    $progressTimeoutSeconds = 300
    $choicePrefix = '[choice] '
    $waitingForChoice = $false
    $stopped = $false
    while (!$stopped) {
        Start-Sleep -Milliseconds $pollMs
        while ($keyboard -and [Console]::KeyAvailable) {
            $key = [Console]::ReadKey($true)
            if ($key.Key -eq [ConsoleKey]::Q -or $key.KeyChar -eq [char]3 -or
                ($key.Key -eq [ConsoleKey]::C -and $key.Modifiers -band [ConsoleModifiers]::Control)) {
                $cancelled = $true
                break
            }
        }
        if ($cancelled) { break }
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
            # An empty line is the adapter's connection check before an input.
            if ($message.Length) {
                $lastProgress.Restart()
                $waitingForChoice = $message.StartsWith($choicePrefix, [StringComparison]::Ordinal)
                if ($waitingForChoice) { $message = $message.Substring($choicePrefix.Length) }
                Write-Host $message
            }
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
        if (!$waitingForChoice -and $lastProgress.Elapsed.TotalSeconds -gt $progressTimeoutSeconds) {
            throw 'No progress for five minutes. Disconnecting AutoBound.'
        }
    }
} catch {
    if ($AssembleOnly) { throw }
    [Console]::Error.WriteLine($_.Exception.Message)
    exit 1
} finally {
    try {
        if ($keyboard) { [Console]::TreatControlCAsInput = $originalMode }
        if ($pipe) { $pipe.Dispose() }
        if ($reader) { $reader.Dispose() }
        if ($cancelled) { Write-Host 'AutoBound stopped.' }
        if ($installed) {
            if (Get-Process -Name Slotbound -ErrorAction SilentlyContinue) {
                Write-Host 'Close Slotbound when ready. Cleanup will run automatically.'
            } else {
                Complete-AutoBoundSession $session $id
                Write-Host 'Temporary loader removed.'
            }
        } elseif ($assembled) {
            Remove-AutoBoundStage $cache $id
        }
    } catch {
        [Console]::Error.WriteLine("Cleanup incomplete. $($_.Exception.Message)")
        $blocked = $true
    } finally {
        if ($locked) { $session.Lock.ReleaseMutex() }
        if ($session) { $session.Lock.Dispose() }
    }
}
if ($blocked) { exit 1 }
if ($cancelled) { exit 130 }
