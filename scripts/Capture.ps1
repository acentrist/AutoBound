#requires -Version 7.2
[CmdletBinding()]
param(
    [string]$GameDir = 'C:\Program Files (x86)\Steam\steamapps\common\Slotbound',
    [string]$SteamExe = 'C:\Program Files (x86)\Steam\steam.exe',
    [string]$LovelyZip,
    [string]$OutDir = (Join-Path (Split-Path -Parent $PSScriptRoot) 'output'),
    [string]$Previous,
    [switch]$WithMechanics,
    [ValidateSet('strategy', 'openings', 'tactics', 'gatekeeper', 'upgrades', 'materials',
                 'expedition', 'tempo', 'sprint', 'openingcase', 'relaycase', 'atlas', 'effects',
                 'counterplay', 'practice', 'synergy', 'pauses', 'pulses', 'scaling')]
    [string]$Study,
    [int]$PracticeWaves,
    [int]$PracticeSteps,
    [string]$PracticePolicy,
    [string]$BattleClock,
    [string]$TempoSpec,
    [int]$TempoWave,
    [string]$RunSpec,
    [int]$BattleLimit,
    [switch]$AssembleOnly,
    [string]$PreviousStudy,
    [string]$PreviousMechanics,
    [ValidateRange(30,86400)][int]$TimeoutSeconds=39600
)
# Only a fresh launch can use this mod directory. Never stop an existing run.
$ErrorActionPreference='Stop'
if ($Study -and $WithMechanics) {throw 'Choose either -Study or -WithMechanics'}
if ($PreviousStudy -and !$Study) {throw 'Use -Study with -PreviousStudy'}
if ($PreviousMechanics -and !$WithMechanics) {throw 'Use -WithMechanics with -PreviousMechanics'}
$kind = if ($Study) { $Study.ToLowerInvariant() } elseif ($WithMechanics) { 'mechanics' } else { 'catalog' }
$standalone = $Study -and $kind -notin 'strategy','openings','tactics','gatekeeper','upgrades','materials'
$collectLab = $WithMechanics -or $Study
if ($standalone -and ($PreviousStudy -or $Previous)) {throw 'Compare the traces offline.'}
$GameDir=(Resolve-Path -LiteralPath $GameDir).Path
$gameExe=Join-Path $GameDir 'Slotbound.exe'
$loader=Join-Path $GameDir 'winmm.dll'
$acf=Join-Path (Split-Path (Split-Path $GameDir -Parent) -Parent) 'appmanifest_4459590.acf'
function Get-CatalogBuild {
    $s=Get-Content -LiteralPath $acf -Raw
    if ($s -notmatch '"appid"\s+"4459590"' -or $s -notmatch '"installdir"\s+"Slotbound"') {throw 'Wrong Steam app'}
    if ($s -notmatch '"buildid"\s+"([0-9]+)"') {throw 'Build not found'}
    return $Matches[1]
}
function Get-CatalogProcess {
    Get-Process -Name Slotbound -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $gameExe }
}
if (!$AssembleOnly) {
    if (Get-Process -Name Slotbound -ErrorAction SilentlyContinue) {throw 'Close Slotbound before capture.'}
    if (!(Test-Path -LiteralPath $SteamExe -PathType Leaf) -or !(Get-Process -Name steam -ErrorAction SilentlyContinue)) {throw 'Start Steam first.'}
    if (Test-Path -LiteralPath $loader) {throw 'Existing winmm.dll. Nothing was changed. Use a clean game folder.'}
}
. (Join-Path $PSScriptRoot 'Workspace.ps1')
$build = Get-CatalogBuild

# Keep the same output layout for standalone experiments and catalog captures.
# An explicitly named offline check can also retain its assembly for inspection.
if ($standalone -or ($AssembleOnly -and $PSBoundParameters.ContainsKey('OutDir'))) {
    if (!$PSBoundParameters.ContainsKey('OutDir') -or (Test-Path -LiteralPath $OutDir)) {
        throw 'Use a fresh -OutDir for this capture.'
    }
    $OutDir = [IO.Path]::GetFullPath($OutDir, (Get-Location).Path)
    $stage = Join-Path $OutDir 'capture'
} else {
    $stage = Join-Path ([IO.Path]::GetTempPath()) ('Slotbound-Catalog-' + [guid]::NewGuid().ToString('N'))
}
$mods = Join-Path $stage 'mods'
$meta = Join-Path $stage 'files.json'
Write-Output "Capture workspace: $stage"

# The Python builder owns defaults, policy dependencies and the preflight checks.
$assembly = @('assemble-capture', $stage, '--game', $GameDir, '--build', $build, '--study', $kind)
foreach ($name in 'PracticeWaves','PracticeSteps','PracticePolicy','BattleClock','TempoSpec','TempoWave','RunSpec','BattleLimit') {
    if ($PSBoundParameters.ContainsKey($name)) {
        $flag = '--' + ($name -creplace '([a-z])([A-Z])', '$1-$2').ToLowerInvariant()
        $assembly += $flag, $PSBoundParameters[$name]
    }
}
& $python -B -X utf8 $AutoBoundCli @assembly
if ($LASTEXITCODE) {throw 'Capture preflight failed. The game folder has not been changed.'}
if ($AssembleOnly) {return}
. (Join-Path $PSScriptRoot 'Lovely.ps1')
if (!$LovelyZip) {
    $LovelyZip=Join-Path $stage "lovely-$LovelyVersion.zip"
    Invoke-WebRequest -Uri $LovelyArchiveUrl -OutFile $LovelyZip -TimeoutSec 60
}
$srcDll=Join-Path $stage 'winmm.dll'
Expand-AutoBoundLovely -ZipPath $LovelyZip -Destination $srcDll
$raw=Join-Path $mods 'tables.tsv'
$complete=if ($collectLab) { Join-Path $mods 'results.jsonl' } else { $raw }
$added=$false
$launched=$null
$failure=$null
try {
    if (Get-CatalogProcess) {throw 'Slotbound is running'}
    [IO.File]::Copy($srcDll,$loader,$false)
    $added=$true
    $since=Get-Date
    Start-Process -FilePath $SteamExe -WindowStyle Hidden -ArgumentList @('-applaunch','4459590','--disable-console','--mod-dir',('"'+$mods+'"'))
    do {
        Start-Sleep -Milliseconds 500
        $active=@(Get-CatalogProcess)
        if ($active.Count -gt 1) {throw 'Multiple game processes'}
        if ($active.Count -eq 1 -and $active[0].StartTime -ge $since) {
            $launched=$active[0]
        }
        if (Test-Path -LiteralPath $complete -PathType Leaf) {break}
        if ((Test-Path -LiteralPath "$mods\status.txt") -and (Select-String -LiteralPath "$mods\status.txt" -Pattern '^failed:' -Quiet)) {throw 'See status.txt for the Lua error'}
        if ($launched -and $launched.HasExited) {throw 'Slotbound exited before capture'}
    } while ((Get-Date) -lt $since.AddSeconds($TimeoutSeconds))
    if (!(Test-Path -LiteralPath $complete -PathType Leaf)) {throw "No complete data. Check $mods\lovely\log"}
    if ((Get-CatalogBuild) -ne $build) {throw 'Steam updated the game during capture. Retry on that build.'}
} catch {
    $failure=$_
} finally {
    if ($launched -and !$launched.HasExited -and (Test-Path -LiteralPath "$mods\lovely\log")) {
        $launched.Refresh()
        if ($launched.CloseMainWindow()) { [void]$launched.WaitForExit(15000) }
    }
    if ($added -and (Test-Path -LiteralPath $loader)) {
        if (!(Get-CatalogProcess) -and (Get-FileHash -LiteralPath $loader).Hash -eq $LovelyDllDigest) {
            Remove-Item -LiteralPath $loader
        } else {Write-Warning "Game still running or DLL changed. Inspect $loader before starting another game."}
    }
}
function Save-CatalogReview([string]$Reason) {
    & $python -B -X utf8 $AutoBoundCli review --mods $mods --build $build --out $OutDir --reason $Reason
    if ($LASTEXITCODE) {Write-Warning "Could not copy diagnostics. Inspect $stage"}
}
if ($standalone) {
    if ($failure) {throw $failure}
    & $python -B -X utf8 $AutoBoundCli $kind $OutDir
    if ($LASTEXITCODE) {throw "Capture check failed. Logs retained in $OutDir"}
    return
}
if ($failure) {
    # The Lab flushes each suite. Preserve readable completed records
    # and truncated streams separately from validated snapshots.
    if ((Test-Path -LiteralPath $raw) -or (Test-Path -LiteralPath "$raw.tmp")) {
        try { Save-CatalogReview incomplete }
        catch { Write-Warning "Could not retain incomplete capture. Inspect $stage" }
    }
    throw $failure
}
$arguments=@('-B','-X','utf8',$AutoBoundCli,'analyze',$raw,'--build',$build,'--out',$OutDir,'--fingerprint',$meta)
if ($Previous) {$arguments+=@('--previous',$Previous)}
& $python @arguments
if ($LASTEXITCODE) {
    Save-CatalogReview catalog
    throw "Analysis failed. Raw snapshot is in $raw"
}

if ($collectLab) {
    $catalogSHA=(Get-FileHash -LiteralPath $raw).Hash.ToLowerInvariant()
    $catalogDir=Join-Path $OutDir ("build-"+$build+"-"+$catalogSHA.Substring(0,12))
}
if ($Study) {
    $parser=if ($Study -eq 'materials') {'materials'} else {'stage-strategy'}
    $studyArgs=@('-B','-X','utf8',$AutoBoundCli,$parser,$complete,'--catalog',$catalogDir,'--out',$OutDir)
    if ($PreviousStudy) {$studyArgs+=@('--previous',$PreviousStudy)}
    & $python @studyArgs
    if ($LASTEXITCODE) {throw "Strategy validation failed. Inputs retained in $stage"}
}
if ($WithMechanics) {
    $labArgs=@('-B','-X','utf8',$AutoBoundCli,'measure',$complete,'--catalog',$catalogDir,'--out',$OutDir)
    if ($PreviousMechanics) {$labArgs+=@('--previous',$PreviousMechanics)}
    & $python @labArgs
    if ($LASTEXITCODE) {
        Save-CatalogReview mechanics
        throw "Mechanics validation failed. Inspect $complete and the measurement report."
    }
    # Both derived files are named for this exact stream. Never infer a pair by
    # timestamp when a second build or a rejected capture is present.
    $labSHA=(Get-FileHash -LiteralPath $complete).Hash.ToLowerInvariant()
    $key=$build+'-'+$labSHA.Substring(0,12)
    $current=Join-Path $OutDir ("mechanics-"+$key)
    foreach ($file in 'database','report') {
        & $python -B -X utf8 $AutoBoundCli $file --snapshot $current
        if ($LASTEXITCODE) {throw "Evidence preserved in $current. Could not run $file."}
    }
    if ($PreviousMechanics -and (Test-Path -LiteralPath (Join-Path $PreviousMechanics 'reference.json'))) {
        $oldAudit=Get-Content -LiteralPath (Join-Path $PreviousMechanics 'audit.json') -Raw | ConvertFrom-Json
        if ($oldAudit.failed -eq 0) {
            $oldKey=(Get-Item -LiteralPath $PreviousMechanics).Name -replace '^mechanics-',''
            $diffFile=Join-Path $OutDir ("compare-"+$oldKey+"-to-"+$key+".json")
            & $python -B -X utf8 $AutoBoundCli compare $PreviousMechanics $current --out $diffFile
            if ($LASTEXITCODE) {throw "Evidence preserved in $current. Could not compare captures."}
        }
    }
}
