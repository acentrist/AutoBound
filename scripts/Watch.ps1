#requires -Version 7.2
[CmdletBinding(DefaultParameterSetName='Play')]
param(
    [Parameter(ParameterSetName='Play')][ValidateRange(0,9999)][int]$Waves = 0,
    [Parameter(ParameterSetName='Play')][string]$GameDir,
    [Parameter(ParameterSetName='Play')][string]$SteamExe,
    [Parameter(ParameterSetName='Play')][string]$LovelyZip,
    [Parameter(ParameterSetName='Play')][string]$RunDir,
    [Parameter(ParameterSetName='Play')][ValidateNotNullOrEmpty()][string]$Resume,
    [Parameter(ParameterSetName='Play')][switch]$NoPointer,
    [Parameter(ParameterSetName='Play')][switch]$TraceLayout,
    [Parameter(ParameterSetName='Play')][switch]$InspectTitle,
    [Parameter(ParameterSetName='Play')][switch]$AssembleOnly,
    [Parameter(ParameterSetName='Progress', Mandatory)][ValidateNotNullOrEmpty()][string]$Progress,
    [Parameter(ParameterSetName='Verify', Mandatory)][ValidateNotNullOrEmpty()][string]$Verify
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
. (Join-Path $PSScriptRoot 'Player.ps1')
$mode = $PSCmdlet.ParameterSetName
if ($mode -ne 'Play') {
    $folder = (Resolve-Path -LiteralPath $PSBoundParameters[$mode]).Path
    $json = $player.Report($folder, $mode -eq 'Progress')
    Write-Output $json
    if ($mode -eq 'Verify' -and ($json | ConvertFrom-Json -AsHashtable).reason -eq 'blocked') { exit 2 }
    return
}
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
function Assert-SlotboundClosed {
    if (Get-Process -Name Slotbound -ErrorAction SilentlyContinue) {
        throw 'Close Slotbound first. The current game has not been changed.'
    }
    if (Test-Path -LiteralPath $loader) {
        throw "An existing loader is present. Nothing was overwritten. Check $loader"
    }
}
if (!$AssembleOnly) {
    Assert-SlotboundClosed
    if (!(Test-Path -LiteralPath $SteamExe -PathType Leaf) -or !(Get-Process -Name steam -ErrorAction SilentlyContinue)) {
        throw 'Start Steam first.'
    }
}
$runs = Join-Path $AutoBoundRoot 'runs'
if (!$RunDir) {
    $RunDir = Join-Path $runs ('watch-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '-' + [guid]::NewGuid().ToString('N').Substring(0,6))
}
$RunDir = [IO.Path]::GetFullPath($RunDir, (Get-Location).Path)
$source = ''
if ($PSBoundParameters.ContainsKey('Resume')) {
    if ([string]::IsNullOrWhiteSpace($Resume) -or $InspectTitle) { throw 'Resume needs a source and cannot inspect the title.' }
    $source = if ($Resume -ieq 'latest') { 'latest' } else { (Resolve-Path -LiteralPath $Resume).Path }
}
$player.Assemble($GameDir, $RunDir, $Waves, [bool]$TraceLayout, [bool]$InspectTitle, !$NoPointer, $source)
if ($player.InstalledBuild -ne $player.Build) {
    Write-Warning (("Slotbound build {0} is newer than catalog {1}. Continuing with runtime checks. " +
                   "An incompatible screen, save or transaction will stop this run.") -f $player.InstalledBuild, $player.Build)
}
Write-Host "Run folder  $RunDir"
if ($AssembleOnly) { return }

. (Join-Path $PSScriptRoot 'Lovely.ps1')
if (!$LovelyZip) {
    [void][IO.Directory]::CreateDirectory($runs)
    $LovelyZip = Join-Path $runs "lovely-$LovelyVersion.zip"
    if (!(Test-Path -LiteralPath $LovelyZip)) {
        Write-Host "Downloading the pinned Lovely $LovelyVersion release."
        $download = Join-Path $RunDir 'lovely-download.tmp'
        Invoke-WebRequest -Uri $LovelyArchiveUrl -OutFile $download -TimeoutSec 90
        if ((Get-FileHash -LiteralPath $download).Hash -ne $LovelyZipDigest) { throw 'Unknown Lovely download' }
        [IO.File]::Move($download,$LovelyZip,$false)
    }
}
$localLoader = Join-Path $RunDir 'winmm.dll'
Expand-AutoBoundLovely -ZipPath $LovelyZip -Destination $localLoader

$mods = Join-Path $RunDir 'mods'
$result = Join-Path $mods 'result.json'
$progress = Join-Path $mods 'progress.txt'
$journal = Join-Path $mods 'watch.jsonl'
$stopFile = Join-Path $mods 'stop.txt'
$added = $false
$launched = $null
# Launcher timeouts use wall time and never change the native game clock.
$pollMs = 300
$titleTimeoutSeconds = 90
$progressTimeoutSeconds = 300
$stopGraceMs = 10000
$closeGraceMs = 20000
$progressOffset = 0L
$lastProgress = [Diagnostics.Stopwatch]::StartNew()
$failure = $null
try {
    Assert-SlotboundClosed
    [IO.File]::Copy($localLoader,$loader,$false)
    $added = $true
    $since = Get-Date
    Write-Host 'Starting a private Stage 1 Endless session. F8 in Slotbound stops play.'
    Write-Host 'Purchases apply only to this run. No saves, achievements or scores will be published.'
    Write-Host 'Hover to inspect. Combat speed and F8 are yours. Other game commands are ignored.'
    if (!$InspectTitle) {
        Write-Host 'A private checkpoint is saved after each completed wave. F8 keeps the last one.'
        Write-Host 'Each absorption uses one donor and a confirmed imprint choice.'
    }
    Write-Host 'Keep this window open. Progress and decisions are saved in the run folder.'
    Start-Process -FilePath $SteamExe -WindowStyle Hidden -ArgumentList @('-applaunch',[string]$player.SteamId,'--disable-console','--mod-dir',('"'+$mods+'"'))
    while ($true) {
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
        if (Test-Path -LiteralPath $progress) {
            # Several confirmations can arrive during a single poll. Read
            # complete UTF-8 lines only, leaving any partial record for later.
            $stream = [IO.File]::Open($progress, 'Open', 'Read', 'ReadWrite')
            try {
                $remaining = $stream.Length - $progressOffset
                if ($remaining -gt 0) {
                    $stream.Position = $progressOffset
                    $bytes = [byte[]]::new($remaining)
                    $got = $stream.Read($bytes, 0, $bytes.Length)
                    $end = [Array]::LastIndexOf($bytes, [byte]10, $got - 1, $got)
                    if ($end -ge 0) {
                        Write-Host ([Text.Encoding]::UTF8.GetString($bytes, 0, $end + 1)) -NoNewline
                        $progressOffset += $end + 1
                        $lastProgress.Restart()
                    }
                }
            } finally {
                $stream.Dispose()
            }
        }
        if (Test-Path -LiteralPath $result -PathType Leaf) { break }
        if ($launched -and $launched.HasExited) {
            $interruption = Join-Path $mods 'interrupted.json'
            if (Test-Path -LiteralPath $interruption -PathType Leaf) {
                throw "The session could not finish recording. Check $interruption"
            }
            throw 'Game closed before the session finished.'
        }
        if ((Get-Date) -gt $since.AddSeconds($titleTimeoutSeconds) -and !(Test-Path -LiteralPath $progress)) {
            throw 'Timed out before the title loaded. Check the Lovely log under the run folder.'
        }
        if ($lastProgress.Elapsed.TotalSeconds -gt $progressTimeoutSeconds) {
            throw 'No new frames for five minutes. Stopping this session. Check the run folder for diagnostics.'
        }
    }
} catch {
    $failure = $_
} finally {
    # Only stop the process created for this run, after the unique mod folder has been observed.
    if ($launched -and !$launched.HasExited -and ((Test-Path -LiteralPath $journal) -or (Test-Path -LiteralPath "$mods\lovely\log"))) {
        if (!(Test-Path -LiteralPath $result)) { [IO.File]::WriteAllText($stopFile,'stop') }
        if (!$launched.WaitForExit($stopGraceMs)) {
            $launched.Refresh()
            if (!$launched.HasExited) {
                [void]$launched.CloseMainWindow()
                [void]$launched.WaitForExit($closeGraceMs)
            }
        }
    }
    if ($added -and (Test-Path -LiteralPath $loader)) {
        # Windows may still enumerate the previous process while it releases the library.
        for ($retry = 0; $retry -lt 40; $retry++) {
            if (!(Get-Process -Name Slotbound -ErrorAction SilentlyContinue)) { break }
            Start-Sleep -Milliseconds 250
        }
        if ((Get-Process -Name Slotbound -ErrorAction SilentlyContinue) -or (Get-FileHash -LiteralPath $loader).Hash -ne $LovelyDllDigest) {
            throw "Could not remove the temporary loader safely. Close Slotbound and inspect $loader before the next launch."
        }
        Remove-Item -LiteralPath $loader
    }
    if ((Test-Path -LiteralPath $localLoader) -and (Get-FileHash -LiteralPath $localLoader).Hash -eq $LovelyDllDigest) {
        Remove-Item -LiteralPath $localLoader
    }
}
if ($failure) {
    if (Test-Path -LiteralPath $journal) {
        Write-Host 'An interrupted wave is not saved. Use -Resume with the run folder for the last confirmed checkpoint.'
    }
    throw $failure
}
Write-Host 'Temporary loader removed. Checking the local journal.'
$summary = $player.Report($RunDir, $false) | ConvertFrom-Json -AsHashtable
if ($summary.reason -eq 'blocked') {
    throw "AutoBound stopped at an unconfirmed control. See session.json and mods\blocked.json under $RunDir"
}
Write-Host ("Stopped after W{0} ({1})." -f $summary.waves, $summary.reason)
if ($summary.ContainsKey('checkpoint') -and !$summary.observed_losses -and $summary.reason -ne 'defeat') {
    Write-Host ("Private checkpoint verified after W{0}. To continue from this folder, run" -f $summary.checkpoint.after)
    Write-Host ('.\AutoBound.cmd -Resume "{0}"' -f $RunDir)
}
Write-Host "Session checked. Open the results in $RunDir"
