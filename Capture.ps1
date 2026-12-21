#requires -Version 7.2
[CmdletBinding()]
param(
    [string]$GameDir = 'C:\Program Files (x86)\Steam\steamapps\common\Slotbound',
    [string]$SteamExe = 'C:\Program Files (x86)\Steam\steam.exe',
    [string]$LovelyZip,
    [string]$OutDir = (Join-Path $PSScriptRoot 'output'),
    [string]$Previous,
    [switch]$WithMechanics,
    [ValidateSet('strategy','openings','tactics','gatekeeper','upgrades','materials','expedition','tempo','sprint','openingcase','relaycase','atlas','effects','counterplay','practice','synergy','pauses','pulses')][string]$Study,
    [ValidateRange(0,9999)][int]$PracticeWaves=0,
    [ValidateRange(1,120)][int]$PracticeSteps=1,
    [ValidateSet('pivot','vanguard','vanguardpivot','endurance')][string]$PracticePolicy='pivot',
    [ValidatePattern('^(?:get|step|native|jit):[0-9]+(?:\.[0-9]+)?$')][string]$BattleClock,
    [ValidatePattern('^(?:(?:get|step|native|profile|jit):[0-9]+(?:\.[0-9]+)?)(?:,(?:get|step|native|profile|jit):[0-9]+(?:\.[0-9]+)?)*$')]
    [string]$TempoSpec = 'get:1,get:1,native:2,native:3,get:3,get:8,step:3,step:8,step:12,profile:1',
    [ValidateRange(1,1000)][int]$TempoWave = 581,
    [ValidatePattern('^[a-z][a-z0-9]*:[0-9]{1,9}:[0-9]{1,4}(,[a-z][a-z0-9]*:[0-9]{1,9}:[0-9]{1,4})*$')]
    [string]$RunSpec = 'focus:137:90',
    [ValidateRange(1,1000000)][int]$BattleLimit = 108000,
    [switch]$AssembleOnly,
    [string]$PreviousStudy,
    [string]$PreviousMechanics,
    [ValidateRange(30,86400)][int]$TimeoutSeconds=39600
)
# Only a fresh launch can use this mod directory. Never stop an existing run.
$ErrorActionPreference='Stop'
if ($Study -and $WithMechanics) {throw 'Choose either -Study or -WithMechanics'}
if ($PreviousStudy -and !$Study) {throw 'Use -Study with -PreviousStudy'}
if ($Study -ne 'practice' -and ($PSBoundParameters.ContainsKey('PracticeWaves') -or $PSBoundParameters.ContainsKey('PracticeSteps') -or $PSBoundParameters.ContainsKey('PracticePolicy'))) {
    throw 'Practice settings require -Study practice.'
}
if ($Study -eq 'practice' -and $PSBoundParameters.ContainsKey('RunSpec')) {throw 'Practice uses the running game settings.'}
if ($Study -ne 'tempo' -and ($PSBoundParameters.ContainsKey('TempoSpec') -or $PSBoundParameters.ContainsKey('TempoWave'))) {
    throw 'Timing experiments require -Study tempo. Expedition clocks are fixed.'
}
if ($Study -eq 'tempo' -and $PSBoundParameters.ContainsKey('RunSpec')) {throw 'Tempo uses a supplied fixture, not a run schedule.'}
if (($Study -eq 'sprint') -ne $PSBoundParameters.ContainsKey('BattleClock')) {
    throw 'Use -BattleClock only with -Study sprint. A sprint requires an explicit clock.'
}
if ($Study -in 'openingcase','relaycase','effects','counterplay','synergy','pauses','pulses' -and $PSBoundParameters.ContainsKey('RunSpec')) {throw 'Supplied cases use fixed schedules.'}
if ($Study -eq 'atlas' -and $PSBoundParameters.ContainsKey('RunSpec')) {throw 'The roster study has no campaign schedule.'}
$instrumented = $Study -in 'expedition','sprint','openingcase','relaycase','counterplay'
$vanguard = $RunSpec -cmatch '(^|,)vanguard:'
$pivot = $RunSpec -cmatch '(^|,)pivot:'
$combined = $RunSpec -cmatch '(^|,)vanguardpivot:'
$extended = $RunSpec -cmatch '(^|,)endurance:'
if ($extended -and ($Study -ne 'expedition' -or $RunSpec -cnotmatch '^endurance:\d+:\d+(,endurance:\d+:\d+)*$')) {
    throw 'Use a separate fixed-clock expedition for Endurance.'
}
if ($extended -and !$PSBoundParameters.ContainsKey('BattleLimit')) { $BattleLimit=600000 }
if ($combined -and ($Study -ne 'expedition' -or $RunSpec -cnotmatch '^vanguardpivot:\d+:\d+(,vanguardpivot:\d+:\d+)*$')) {
    throw 'Use a separate fixed-clock expedition for Vanguard with Pivot.'
}
if ($pivot -and ($Study -ne 'expedition' -or $RunSpec -cnotmatch '^pivot:\d+:\d+(,pivot:\d+:\d+)*$')) {
    throw 'Use a separate fixed-clock expedition for Pivot.'
}
if ($vanguard -and ($Study -ne 'expedition' -or $RunSpec -cnotmatch '^vanguard:\d+:\d+(,vanguard:\d+:\d+)*$')) {
    throw 'Use a separate fixed-clock expedition for Vanguard.'
}
$standalone = $instrumented -or $Study -in 'tempo','atlas','effects','practice','synergy','pauses','pulses'
$collectLab = $WithMechanics -or $Study
$GameDir=(Resolve-Path -LiteralPath $GameDir).Path
$gameExe=Join-Path $GameDir 'Slotbound.exe'
$loader=Join-Path $GameDir 'winmm.dll'
$acf=Join-Path (Split-Path (Split-Path $GameDir -Parent) -Parent) 'appmanifest_4459590.acf'
$zipDigest='7f481f984ab8ee633c90ce18220c88a2da8f93ca86b6c3e3ff70a725c05807ab'
$dllDigest='6f707d32ff022f155584340bfb19cd93205cb47234e8bec80ccfc747222dfea2'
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
$python=(Get-Command python.exe -CommandType Application | Select-Object -First 1).Source
& $python -c 'import sys; sys.exit(0 if sys.version_info>=(3,11) else 1)'
if ($LASTEXITCODE) {throw 'Python 3.11+ is required'}
$build=Get-CatalogBuild
$files=[ordered]@{}
foreach ($name in 'Slotbound.exe','Slotbound.dat','love.dll','lua51.dll') {
    $files[$name]=(Get-FileHash -LiteralPath (Join-Path $GameDir $name) -Algorithm SHA256).Hash.ToLowerInvariant()
}
$stage=Join-Path ([IO.Path]::GetTempPath()) ('Slotbound-Catalog-'+[guid]::NewGuid().ToString('N'))
if ($standalone) {
    if (!$PSBoundParameters.ContainsKey('OutDir') -or (Test-Path -LiteralPath $OutDir)) {
        throw 'Use a fresh -OutDir for this capture.'
    }
    if ($PreviousStudy -or $Previous) {throw 'Compare the traces offline.'}
    $OutDir=[System.IO.Path]::GetFullPath($OutDir, (Get-Location).Path)
    $stage=Join-Path $OutDir 'capture'
    $revision=git -C $PSScriptRoot rev-parse --verify HEAD 2>$null
    $files['revision']=if ($LASTEXITCODE) {'unversioned'} else {$revision}
    $files['study']=$Study
    $files['build']=$build
    if ($Study -eq 'practice') {
        $files['waves']=$PracticeWaves
        $files['steps']=$PracticeSteps
        $files['policy']=$PracticePolicy.ToLowerInvariant()
    } elseif ($Study -eq 'tempo') {
        $files['spec']=$TempoSpec
        $files['wave']=$TempoWave
    } elseif ($Study -notin 'openingcase','relaycase','atlas','effects','counterplay','synergy','pauses','pulses') { $files['spec']=$RunSpec }
    if ($Study -eq 'sprint') { $files['clock']=$BattleClock }
    $files['battle_limit']=$BattleLimit
}
$mods=Join-Path $stage 'mods'
$catalog=Join-Path $mods 'Catalog'
[void][IO.Directory]::CreateDirectory($catalog)
Write-Output "Capture workspace: $stage"
foreach ($name in 'lovely.toml','observe.lua') {
    $src=Join-Path $PSScriptRoot "Catalog\$name"
    Copy-Item -LiteralPath $src -Destination $catalog
    $files[$name]=(Get-FileHash -LiteralPath $src -Algorithm SHA256).Hash.ToLowerInvariant()
}
if ($standalone -and $Study -ne 'practice') {
    # Mute the normal title's save-on-exit as well as the detached recorder.
    # Put this in the staged boot payload so the scheduled collector stays byte-identical.
    $manifest=Join-Path $catalog 'lovely.toml'
    $manifestText=[IO.File]::ReadAllText($manifest)
    $guardPath=Join-Path $PSScriptRoot 'Practice/00_before.lua'
    $guard=[IO.File]::ReadAllText($guardPath)
    $entry='pcall(require, "stage1_catalog")'
    if ($manifestText.Split($entry,[StringSplitOptions]::None).Count -ne 2 -or $guard.Contains("'''")) {
        throw 'Unexpected boot guard template'
    }
    $payload="do`n"+$guard+"`nend`n"+$entry
    [IO.File]::WriteAllText($manifest,$manifestText.Replace($entry,$payload),[Text.UTF8Encoding]::new($false))
    $files['boot_guard']=(Get-FileHash -LiteralPath $guardPath).Hash.ToLowerInvariant()
    $files['lovely.toml']=(Get-FileHash -LiteralPath $manifest).Hash.ToLowerInvariant()
}
if ($collectLab) {
    $lab=Join-Path $PSScriptRoot 'Lab'
    $parts=@(Get-ChildItem -LiteralPath $lab -File -Filter '*.lua' | Sort-Object Name)
    if ($parts[0].Name -ne '00_setup.lua' -or $parts[-1].Name -ne '99_run.lua') {throw 'Incomplete Lab sources'}
    # Keep the Lab byte-identical for earlier replays. Apply expedition hooks
    # only in this new capture, including when OutDir is inside a Git checkout.
    if ($instrumented) {
        $overlay=Join-Path $stage 'driver'
        $overlayLab=Join-Path $overlay 'Lab'
        [void][IO.Directory]::CreateDirectory($overlayLab)
        $changed='98_journey.lua','98_series.lua'
        foreach ($name in $changed) {
            [IO.File]::Copy((Join-Path $lab $name),(Join-Path $overlayLab $name),$false)
        }
        $patch=Join-Path $PSScriptRoot 'Expedition\journey.patch'
        $files['Expedition/journey.patch']=(Get-FileHash -LiteralPath $patch).Hash.ToLowerInvariant()
        $ceiling=$env:GIT_CEILING_DIRECTORIES
        try {
            $env:GIT_CEILING_DIRECTORIES=$stage
            & git -c core.autocrlf=false -C $overlay apply --no-index --whitespace=error --include=Lab/98_journey.lua --include=Lab/98_series.lua $patch
            if ($LASTEXITCODE) {throw 'Expedition hooks do not match this Lab. Inspect the changed source.'}
        } finally { $env:GIT_CEILING_DIRECTORIES=$ceiling }
        $parts=@(foreach ($part in $parts) {
            if ($changed -contains $part.Name) {
                $new=Get-Item -LiteralPath (Join-Path $overlayLab $part.Name)
                if ((Get-FileHash $new.FullName).Hash -eq (Get-FileHash $part.FullName).Hash) {throw 'Expedition hooks were not applied'}
                $new
            } else { $part }
        })
    }
    $source=Join-Path $catalog 'observe.lua'
    $observer=[IO.File]::ReadAllText($source)
    $marker='pcall(collect)'
    if (($observer.Split($marker,[StringSplitOptions]::None)).Count -ne 2) {throw 'Catalog entry point changed'}
    if ($Study -eq 'practice') {
        # Do not stage the simulator, its RNG or its test profile in the visible game.
        $sections=@("local Run={waves=$PracticeWaves,steps=$PracticeSteps,policy='$($files['policy'])'}")
        $practice=@(Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot 'Practice') -File -Filter '*.lua' | Sort-Object Name)
        $sources=@('Lab/00_setup.lua','Lab/85_session_helpers.lua','Expedition/20_policy.lua',
            'Expedition/22_choices.lua','Expedition/24_hammer.lua')
        if ($PracticePolicy -ne 'vanguard') { $sources+='Pivot/10_route.lua' }
        if ($PracticePolicy -ne 'pivot') {
            $roster=Join-Path $stage 'roster.lua'
            $null=& $python -B -X utf8 (Join-Path $PSScriptRoot 'roster_index.py') --lua $roster
            if ($LASTEXITCODE) {throw 'Invalid roster book.'}
            $sources+='roster.lua','Roster/10_transfer.lua','Roster/20_field.lua','Roster/30_plan.lua','Roster/35_choices.lua'
        }
        if ($PracticePolicy -in 'vanguardpivot','endurance') { $sources+='Pivot/25_priorities.lua' }
        if ($PracticePolicy -eq 'endurance') {
            $sources+='Endurance/05_orders.lua','Endurance/10_policy.lua','Endurance/15_prompts.lua'
        }
        $sources+=@($practice | ForEach-Object { 'Practice/'+$_.Name })
        foreach ($relative in $sources) {
            $path=Join-Path $PSScriptRoot $relative
            if ($relative -eq 'roster.lua') { $path=$roster }
            $files[$relative]=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
            $code=[IO.File]::ReadAllText($path)
            if ($relative -eq 'Practice/00_before.lua') {
                $beforeRun=$code
                continue
            }
            if ($relative -eq 'Lab/00_setup.lua') {
                $code=$code.Substring(0,$code.IndexOf('local function area()'))+"`nlocal Expedition={}"
            } elseif ($relative -eq 'Lab/85_session_helpers.lua') {
                $code=$code.Substring(0,$code.IndexOf('local function privateHandler'))
            } elseif ($relative -eq 'Expedition/24_hammer.lua') {
                $code=$code.Substring(0,$code.IndexOf('function H.play('))+"end`n"
            }
            $sections+=$code
        }
    } else {
    $sections=foreach ($part in $parts) {
        if ($instrumented -and $part.Name -eq '99_run.lua') {
            "local Expedition={spec='$RunSpec',battleLimit=$BattleLimit}"
            $expedition=@(Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot 'Expedition') -File -Filter '*.lua' | Sort-Object Name)
            if (!$expedition -or $expedition[-1].Name -ne '99_expedition.lua') {throw 'Incomplete expedition'}
            foreach ($src in $expedition) {
                $files["Expedition/"+$src.Name]=(Get-FileHash -LiteralPath $src.FullName).Hash.ToLowerInvariant()
                $snippet=[IO.File]::ReadAllText($src.FullName)
                if ($extended -and $src.Name -eq '99_expedition.lua') {
                    $limit='cfg.waves<=1000'
                    if ($snippet.Split($limit,[StringSplitOptions]::None).Count -ne 2) {
                        throw 'Expedition horizon guard changed.'
                    }
                    $snippet=$snippet.Replace($limit,'cfg.waves<=Expedition.horizon')
                }
                $snippet
            }
            if ($pivot -or $combined -or $extended) {
                $routing=@('Pivot/10_route.lua')
                if ($pivot) { $routing+='Pivot/20_adapter.lua' }
                foreach ($relative in $routing) {
                    $path=Join-Path $PSScriptRoot $relative
                    $files[$relative]=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
                    [IO.File]::ReadAllText($path)
                }
            }
            if ($vanguard -or $combined -or $extended) {
                $roster=Join-Path $stage 'roster.lua'
                $null=& $python -B -X utf8 (Join-Path $PSScriptRoot 'roster_index.py') --lua $roster
                if ($LASTEXITCODE) {throw 'Invalid roster book.'}
                $files['roster.lua']=(Get-FileHash -LiteralPath $roster -Algorithm SHA256).Hash.ToLowerInvariant()
                [IO.File]::ReadAllText($roster)
                foreach ($relative in 'Roster/10_transfer.lua','Roster/20_field.lua','Roster/30_plan.lua',
                                        'Roster/35_choices.lua','Roster/40_adapter.lua') {
                    $path=Join-Path $PSScriptRoot $relative
                    $files[$relative]=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
                    [IO.File]::ReadAllText($path)
                }
            }
            if ($combined -or $extended) {
                $adapters=@('Pivot/25_priorities.lua','Pivot/30_vanguard.lua','Clock/10_receipts.lua')
                if ($extended) {
                    $adapters+='Endurance/05_orders.lua','Endurance/10_policy.lua',
                               'Endurance/15_prompts.lua','Endurance/20_adapter.lua','Endurance/30_credits.lua'
                }
                foreach ($relative in $adapters) {
                    $path=Join-Path $PSScriptRoot $relative
                    $files[$relative]=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
                    [IO.File]::ReadAllText($path)
                }
            }
            if ($Study -in 'openingcase','relaycase','counterplay') {
                $suiteDir=@{openingcase='OpeningCase';relaycase='Succession';counterplay='Counterplay'}[$Study]
                $supply=Join-Path $stage 'supply.lua'
                & $python -B -X utf8 (Join-Path $PSScriptRoot "$Study.py") $supply --lua
                if ($LASTEXITCODE) {throw 'Invalid fixture inputs.'}
                [IO.File]::ReadAllText($supply)
                $inputs=@("$suiteDir/supply.json",'Succession/10_fixture.lua')
                if ($Study -eq 'counterplay') {
                    $inputs+='Strategy/00_setup.lua','Strategy/50_checkpoints.lua'
                }
                $inputs+="$suiteDir/90_cases.lua"
                foreach ($relative in $inputs) {
                    $path=Join-Path $PSScriptRoot $relative
                    $files[$relative]=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
                    if ($relative.EndsWith('.lua')) { [IO.File]::ReadAllText($path) }
                }
            }
            if ($Study -eq 'sprint') {
                "local Tempo={clock='$BattleClock'}"
                foreach ($relative in 'Tempo/00_rates.lua','Tempo/05_native.lua','Sprint/clock.lua') {
                    $path=Join-Path $PSScriptRoot $relative
                    $files[$relative]=(Get-FileHash -LiteralPath $path).Hash.ToLowerInvariant()
                    [IO.File]::ReadAllText($path)
                }
            }
        } elseif ($Study -eq 'atlas' -and $part.Name -eq '99_run.lua') {
            'do local forms,roster=assert(suites.branches),assert(suites.roster)'
            'suites={atlas=function()return {branches=forms(),picker=roster()}end} end'
        } elseif ($Study -eq 'materials' -and $part.Name -eq '99_run.lua') {
            'suites={golden_delivery=assert(suites.golden_delivery),hammer_time=assert(suites.hammer_time)}'
        } elseif ($Study -and $part.Name -eq '99_run.lua') {
            $common=@(Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot 'Strategy') -File -Filter '*.lua' | Sort-Object Name)
            if (!$common -or $common[0].Name -ne '00_setup.lua') {throw 'Missing strategy setup'}
            $folder=@{openings='Opening'; tactics='Tactics'; gatekeeper='Gatekeeper'; upgrades='Upgrades'; tempo='Tempo'; effects='Effects'; synergy='Synergy'; pauses='Pauses'; pulses='Pulses'}[$Study]
            if ($Study -eq 'tempo') { "local Tempo={spec='$TempoSpec',wave=$TempoWave,limit=$BattleLimit}" }
            $extra=@()
            if ($folder) {
                $extra=@(Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot $folder) -File -Filter '*.lua' | Sort-Object Name)
                if (!$extra) {throw "Missing $folder sources"}
            }
            if ($Study -in 'synergy','pulses') {
                $ordered=@($common[0],(Get-Item -LiteralPath (Join-Path $PSScriptRoot 'Effects/10_contact.lua'))) + $extra
            } elseif ($Study -in 'effects','pauses') {
                $ordered=@($common[0]) + $extra
            } elseif ($Study -eq 'tactics') {
                if ($extra[0].Name -ne '00_reuse.lua') {throw 'Missing tactics setup'}
                $ordered=@($extra[0]) + $common + @($extra | Select-Object -Skip 1)
            } else {
                $ordered=$common + $extra
            }
            foreach ($studyFile in $ordered) {
                $relative=$studyFile.Directory.Name + '/' + $studyFile.Name
                $files[$relative]=(Get-FileHash -LiteralPath $studyFile.FullName).Hash.ToLowerInvariant()
                [IO.File]::ReadAllText($studyFile.FullName)
            }
        }
        $files["Lab/"+$part.Name]=(Get-FileHash -LiteralPath $part.FullName).Hash.ToLowerInvariant()
        [IO.File]::ReadAllText($part.FullName)
    }
    }
    $observer=$observer.Replace($marker,'pcall(function() collect(); runLab() end)')
    $program="local function runLab()`n"+($sections -join "`n")+"`nend`n"+$observer
    if ($Study -eq 'practice') {
        if (!$beforeRun) {throw 'Missing practice save isolation'}
        $program=$beforeRun+"`n"+$program
    }
    [IO.File]::WriteAllText($source,$program,[Text.UTF8Encoding]::new($false))
    $files['combined.lua']=(Get-FileHash -LiteralPath $source).Hash.ToLowerInvariant()
}
$meta=Join-Path $stage 'files.json'
$files | ConvertTo-Json | Set-Content -LiteralPath $meta -Encoding utf8
if ($standalone) {
    & $python -B -X utf8 (Join-Path $PSScriptRoot 'expedition_preflight.py') $stage (Join-Path $GameDir 'lua51.dll')
    if ($LASTEXITCODE) {throw 'Capture preflight failed. The game folder has not been changed.'}
}
if ($AssembleOnly) {return}
if (!$LovelyZip) {
    $LovelyZip=Join-Path $stage 'lovely-0.10.0.zip'
    Invoke-WebRequest -Uri 'https://github.com/ethangreen-dev/lovely-injector/releases/download/v0.10.0/lovely-x86_64-pc-windows-msvc.zip' -OutFile $LovelyZip -TimeoutSec 60
}
if ((Get-FileHash -LiteralPath $LovelyZip -Algorithm SHA256).Hash -ne $zipDigest){throw 'Unexpected Lovely archive'}
$zip=[IO.Compression.ZipFile]::OpenRead((Resolve-Path -LiteralPath $LovelyZip).Path)
$srcDll=Join-Path $stage 'winmm.dll'
try {
    [IO.Compression.ZipFileExtensions]::ExtractToFile($zip.GetEntry('winmm.dll'),$srcDll,$false)
} finally { $zip.Dispose() }
if ((Get-FileHash -LiteralPath $srcDll).Hash -ne $dllDigest) {throw 'Unexpected Lovely DLL'}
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
        if (!(Get-CatalogProcess) -and (Get-FileHash -LiteralPath $loader).Hash -eq $dllDigest) {
            Remove-Item -LiteralPath $loader
        } else {Write-Warning "Game still running or DLL changed. Inspect $loader before starting another game."}
    }
}
function Save-CatalogReview([string]$Reason) {
    & $python -B -X utf8 (Join-Path $PSScriptRoot 'review.py') --mods $mods --build $build --out $OutDir --reason $Reason
    if ($LASTEXITCODE) {Write-Warning "Could not copy diagnostics. Inspect $stage"}
}
if ($standalone) {
    if ($failure) {throw $failure}
    & $python -B -X utf8 (Join-Path $PSScriptRoot "$Study.py") $OutDir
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
$arguments=@('-B','-X','utf8',(Join-Path $PSScriptRoot 'analyze.py'),$raw,'--build',$build,'--out',$OutDir,'--fingerprint',$meta)
if ($Previous) {$arguments+=@('--previous',$Previous)}
& $python @arguments
if ($LASTEXITCODE) {
    Save-CatalogReview catalog
    throw "Analysis failed. Raw snapshot is in $raw"
}

if ($Study) {
    $catalogSHA=(Get-FileHash -LiteralPath $raw).Hash.ToLowerInvariant()
    $catalogDir=Join-Path $OutDir ("build-"+$build+"-"+$catalogSHA.Substring(0,12))
    $parser=if ($Study -eq 'materials') {'materials.py'} else {'stage_strategy.py'}
    $studyArgs=@('-B','-X','utf8',(Join-Path $PSScriptRoot $parser),$complete,'--catalog',$catalogDir,'--out',$OutDir)
    if ($PreviousStudy) {$studyArgs+=@('--previous',$PreviousStudy)}
    & $python @studyArgs
    if ($LASTEXITCODE) {throw "Strategy validation failed. Inputs retained in $stage"}
}
if ($WithMechanics) {
    $catalogSHA=(Get-FileHash -LiteralPath $raw).Hash.ToLowerInvariant()
    $catalogDir=Join-Path $OutDir ("build-"+$build+"-"+$catalogSHA.Substring(0,12))
    $labArgs=@('-B','-X','utf8',(Join-Path $PSScriptRoot 'measure.py'),$complete,'--catalog',$catalogDir,'--out',$OutDir)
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
    foreach ($file in 'database.py','report.py') {
        & $python -B -X utf8 (Join-Path $PSScriptRoot $file) --snapshot $current
        if ($LASTEXITCODE) {throw "Evidence preserved in $current. Could not run $file."}
    }
    if ($PreviousMechanics -and (Test-Path -LiteralPath (Join-Path $PreviousMechanics 'reference.json'))) {
        $oldAudit=Get-Content -LiteralPath (Join-Path $PreviousMechanics 'audit.json') -Raw | ConvertFrom-Json
        if ($oldAudit.failed -eq 0) {
            $oldKey=(Get-Item -LiteralPath $PreviousMechanics).Name -replace '^mechanics-',''
            $diffFile=Join-Path $OutDir ("compare-"+$oldKey+"-to-"+$key+".json")
            & $python -B -X utf8 (Join-Path $PSScriptRoot 'compare.py') $PreviousMechanics $current --out $diffFile
            if ($LASTEXITCODE) {throw "Evidence preserved in $current. Could not compare captures."}
        }
    }
}
