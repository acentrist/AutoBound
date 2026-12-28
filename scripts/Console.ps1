# The Lua session sends one tagged line per event. Only the tag controls
# timeouts and exit status. Empty lines are connectivity checks.
function Read-AutoBoundMessage([string]$Line) {
    if ($Line -cnotmatch '^\[(progress|choice|stop|blocked)\] (.*)$') {
        throw 'Unexpected AutoBound progress message.'
    }
    Write-Host $Matches[2]
    return $Matches[1]
}

function Test-AutoBoundStopKey {
    while ([Console]::KeyAvailable) {
        $key = [Console]::ReadKey($true)
        if ($key.Key -eq [ConsoleKey]::Q -or $key.KeyChar -eq [char]3 -or
            ($key.Key -eq [ConsoleKey]::C -and $key.Modifiers -band [ConsoleModifiers]::Control)) {
            return $true
        }
    }
    return $false
}

function Wait-AutoBoundPlayer($Pipe, $Connected, [string]$GameExe, [datetime]$Since, [bool]$Keyboard) {
    $pollMs = 250
    $titleTimeoutSeconds = 90
    $progressTimeoutSeconds = 300
    $lastProgress = [Diagnostics.Stopwatch]::StartNew()
    $waitingForChoice = $false
    $launched = $reader = $null
    try {
        while ($true) {
            Start-Sleep -Milliseconds $pollMs
            if ($Keyboard -and (Test-AutoBoundStopKey)) { return 'cancelled' }
            if (!$launched) {
                $candidates = @(Get-Process -Name Slotbound -ErrorAction SilentlyContinue)
                if ($candidates.Count -gt 1) { throw 'Multiple game processes. No process was selected.' }
                if ($candidates.Count -eq 1) {
                    $launched = $candidates[0]
                    if ($launched.Path -ne $GameExe -or $launched.StartTime -lt $Since) { throw 'Unexpected game launch' }
                }
            }
            if (!$reader -and $Connected.IsCompleted) {
                [void]$Connected.GetAwaiter().GetResult()
                $reader = [IO.StreamReader]::new($Pipe)
                $line = $reader.ReadLineAsync()
            }
            while ($reader -and $line.IsCompleted) {
                $message = $line.GetAwaiter().GetResult()
                if ($null -eq $message) {
                    if ($launched -and !$launched.HasExited) { Write-Host 'The progress connection closed.' }
                    return 'stop'
                }
                if ($message.Length) {
                    $eventType = Read-AutoBoundMessage $message
                    if ($eventType -in 'stop','blocked') { return $eventType }
                    $lastProgress.Restart()
                    # The game may stop drawing while the player is away.
                    $waitingForChoice = $eventType -eq 'choice'
                }
                $line = $reader.ReadLineAsync()
            }
            if ($launched -and $launched.HasExited) {
                if (!$reader) { throw 'Slotbound closed before AutoBound connected.' }
                return 'stop'
            }
            if (!$reader -and (Get-Date) -gt $Since.AddSeconds($titleTimeoutSeconds)) {
                throw 'Timed out waiting for Slotbound to load AutoBound.'
            }
            if (!$waitingForChoice -and $lastProgress.Elapsed.TotalSeconds -gt $progressTimeoutSeconds) {
                throw 'No progress for five minutes. Disconnecting AutoBound.'
            }
        }
    } finally {
        if ($reader) { $reader.Dispose() }
    }
}
