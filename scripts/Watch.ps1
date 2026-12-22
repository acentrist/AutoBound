#requires -Version 7.2
[CmdletBinding()]
param(
    [ValidateRange(0,9999)][int]$Waves = 0,
    [string]$GameDir = 'C:\Program Files (x86)\Steam\steamapps\common\Slotbound',
    [string]$SteamExe = 'C:\Program Files (x86)\Steam\steam.exe',
    [string]$LovelyZip,
    [string]$RunDir,
    [string]$Resume,
    [switch]$NoPointer,
    [switch]$NoBulk,
    [switch]$TraceLayout,
    [switch]$InspectTitle,
    [switch]$AssembleOnly
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
. (Join-Path $PSScriptRoot 'Workspace.ps1')
$GameDir = (Resolve-Path -LiteralPath $GameDir).Path
$gameExe = Join-Path $GameDir 'Slotbound.exe'
$loader = Join-Path $GameDir 'winmm.dll'
$zipDigest = '7f481f984ab8ee633c90ce18220c88a2da8f93ca86b6c3e3ff70a725c05807ab'
$dllDigest = '6f707d32ff022f155584340bfb19cd93205cb47234e8bec80ccfc747222dfea2'
$archiveURL = 'https://github.com/ethangreen-dev/lovely-injector/releases/download/v0.10.0/lovely-x86_64-pc-windows-msvc.zip'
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
$buildArgs = @('--assemble',$RunDir,'--game',$GameDir,'--waves',$Waves)
if ($Resume) {
    if ($Resume -eq 'latest') { $Resume = 'latest' }
    else { $Resume = (Resolve-Path -LiteralPath $Resume).Path }
    $buildArgs += '--resume', $Resume
}
if ($TraceLayout) { $buildArgs += '--trace' }
if ($NoPointer) { $buildArgs += '--no-pointer' }
if ($NoBulk) { $buildArgs += '--no-bulk' }
if ($InspectTitle) { $buildArgs += '--inspect' }
& $python -B -X utf8 $AutoBoundCli watch @buildArgs
if ($LASTEXITCODE) { throw 'Watch assembly did not pass. No game files were changed.' }
Write-Host "Run folder  $RunDir"
if ($AssembleOnly) { return }

if (!$LovelyZip) {
    [void][IO.Directory]::CreateDirectory($runs)
    $LovelyZip = Join-Path $runs 'lovely-0.10.0.zip'
    if (!(Test-Path -LiteralPath $LovelyZip)) {
        Write-Host 'Downloading the pinned Lovely 0.10.0 release.'
        $download = Join-Path $RunDir 'lovely-download.tmp'
        Invoke-WebRequest -Uri $archiveURL -OutFile $download -TimeoutSec 90
        if ((Get-FileHash -LiteralPath $download).Hash -ne $zipDigest) { throw 'Unknown Lovely download' }
        [IO.File]::Move($download,$LovelyZip,$false)
    }
}
if ((Get-FileHash -LiteralPath $LovelyZip).Hash -ne $zipDigest) { throw 'Unexpected Lovely archive' }
$archive = [IO.Compression.ZipFile]::OpenRead((Resolve-Path -LiteralPath $LovelyZip).Path)
$localLoader = Join-Path $RunDir 'winmm.dll'
try {
    [IO.Compression.ZipFileExtensions]::ExtractToFile($archive.GetEntry('winmm.dll'),$localLoader,$false)
} finally {
    $archive.Dispose()
}
if ((Get-FileHash -LiteralPath $localLoader).Hash -ne $dllDigest) { throw 'Unexpected Lovely DLL' }

$mods = Join-Path $RunDir 'mods'
$result = Join-Path $mods 'result.json'
$progress = Join-Path $mods 'progress.txt'
$journal = Join-Path $mods 'watch.jsonl'
$stopFile = Join-Path $mods 'stop.txt'
$added = $false
$launched = $null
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
        if ($NoBulk) { Write-Host 'Absorption mode   Individual only (-NoBulk).' }
        else { Write-Host 'Absorption mode   Hold for verified groups. Individual for marks and other transfers.' }
    }
    Write-Host 'Keep this window open. Progress and decisions are saved in the run folder.'
    Start-Process -FilePath $SteamExe -WindowStyle Hidden -ArgumentList @('-applaunch','4459590','--disable-console','--mod-dir',('"'+$mods+'"'))
    while ($true) {
        Start-Sleep -Milliseconds 300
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
        if ((Get-Date) -gt $since.AddSeconds(90) -and !(Test-Path -LiteralPath $progress)) {
            throw 'Timed out before the title loaded. Check the Lovely log under the run folder.'
        }
        if ($lastProgress.Elapsed.TotalSeconds -gt 300) {
            throw 'No new frames for five minutes. Stopping this session. Check the run folder for diagnostics.'
        }
    }
} catch {
    $failure = $_
} finally {
    # Only stop the process created for this run, after the unique mod folder has been observed.
    if ($launched -and !$launched.HasExited -and ((Test-Path -LiteralPath $journal) -or (Test-Path -LiteralPath "$mods\lovely\log"))) {
        if (!(Test-Path -LiteralPath $result)) { [IO.File]::WriteAllText($stopFile,'stop') }
        if (!$launched.WaitForExit(10000)) {
            $launched.Refresh()
            if (!$launched.HasExited) {
                [void]$launched.CloseMainWindow()
                [void]$launched.WaitForExit(20000)
            }
        }
    }
    if ($added -and (Test-Path -LiteralPath $loader)) {
        # Windows may still enumerate the previous process while it releases the library.
        for ($retry = 0; $retry -lt 40; $retry++) {
            if (!(Get-Process -Name Slotbound -ErrorAction SilentlyContinue)) { break }
            Start-Sleep -Milliseconds 250
        }
        if ((Get-Process -Name Slotbound -ErrorAction SilentlyContinue) -or (Get-FileHash -LiteralPath $loader).Hash -ne $dllDigest) {
            throw "Could not remove the temporary loader safely. Close Slotbound and inspect $loader before the next launch."
        }
        Remove-Item -LiteralPath $loader
    }
    if ((Test-Path -LiteralPath $localLoader) -and (Get-FileHash -LiteralPath $localLoader).Hash -eq $dllDigest) {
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
& $python -B -X utf8 $AutoBoundCli watch --verify $RunDir
if ($LASTEXITCODE -eq 2 -and (Test-Path -LiteralPath (Join-Path $RunDir 'session.json'))) {
    throw "AutoBound stopped at an unconfirmed control. See session.json and mods\blocked.json under $RunDir"
}
if ($LASTEXITCODE) { throw "The session could not be verified. See $RunDir" }
$summary = Get-Content -LiteralPath (Join-Path $RunDir 'session.json') -Raw | ConvertFrom-Json -AsHashtable
if ($summary.ContainsKey('checkpoint') -and !$summary.observed_losses -and $summary.reason -ne 'defeat') {
    Write-Host ("Private checkpoint verified after W{0}. To continue from this folder, run" -f $summary.checkpoint.after)
    Write-Host ('.\AutoBound.cmd -Resume "{0}"' -f $RunDir)
}
Write-Host "Session checked. Open the results in $RunDir"
