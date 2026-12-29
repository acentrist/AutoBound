# Measuring battle speed

## Visible player

The [current launcher](../Player.md#choosing-a-pace) uses quick controls only when accelerating the game. Earlier experiments varied these settings independently. **Fast** means quick controls and **Normal** means a visible cursor. The clock column records the acceleration used.

The console divides battle time by wall time in combat. Preparation includes shopping, spins, selection and absorption. Startup is separate.

## Skipping optional training

The [training rule](../policy/Lineup.md#when-training-pauses) first matched the archived [continuous run](../../output/stage1-27477013/expeditions/continuous_run.csv) at W501 admission. The lead was already LV27,755. A lower level threshold would have saved no additional turns on that route.

W502–1000 contained 2,711 regular spins, 77 Stone spins and 11,512 absorptions. At estimated normal control costs of 3.518, 3.048 and 1.003 seconds respectively, those actions account for about 5 hours 55 minutes. This estimates preparation alone. Skipping rolls changes later draws, earnings and battle duration.

### Consecutive battles at LV10,000

The [wave records](../../output/stage1-27477013/expeditions/training_pause.csv) cover separate series on build 27477013. Each started with a supplied formation, four ordinary followers and the recruiting Seraph scaled to LV10,000 using the game's level multipliers. The pre-W1001 team came from W525. The final team came from a W1680 snapshot. The follower source column identifies the initial recruits. Each series kept its battlefield and random stream across waves, including any new recruits. It used no spins or absorptions.

The detached game ran combat at native 3× with 60 Hz updates or the accelerated player's adaptive steps. It used the player's field decision and formation, with simulated UI state and direct placement. Series A–C supplied a settled grid and fresh turn counters. Series D–H read the grid, counters and start controls from the game. All battles required game admission and a victory result to advance. These trials omit rendering, cursor travel and shopping.

Seven series completed 114 battles with 7 HP and four followers at every settlement. The longest streak was W950–1000. The 15 native and 99 accelerated victories include repeated waves. Both accelerated runs through W1000 selected Eclipse training at W1001. Testing stopped at that choice. The final-team series started separately.

W1680 reached the 14,000-update observation limit with 7 HP and four followers. It remains unresolved. See the [earlier boss trial](../policy/Equipment.md#orc-arch-shaman-at-w1680) for a longer observation at a different lead level.

## Historical clock comparisons

The following observations predate subsequent changes to run reporting. They describe these sessions only.

On Steam build 27477013, two W153 runs with Fast controls each scored 15,300 locally. Only the run using the original game clock updated Open Forest Global. All accelerated runs in this comparison ended **Not ranked**.

| Controls | Clock | Retire at | Prep (real s) | Combat (real s) | Battle clock (s) | Combat rate | Personal best on Global |
|---|---|---:|---:|---:|---:|---:|---|
| Normal | Original | W152 | 5,651.7 | 843.6 | 2,341.0 | 2.78× | W150 → W152 |
| Fast | 100× target | W153 | 103.7 | 80.9 | 2,634.5 | 32.56× | Stayed W152 |
| Fast | Original | W153 | 4,224.2 | 728.6 | 2,013.6 | 2.76× | W152 → W153 |
| Fast | Fixed steps, 100× target | W154 | 221.5 | 178.9 | 2,530.2 | 14.14× | Stayed W153 |
| Fast | Prep only, resumed at W39 | W154 | 257.4 | 799.5 | 2,215.8 | 2.77× | Stayed W153 |
| Fast | Prep only, uninterrupted | W154 | 306.5 | 933.2 | 2,598.3 | 2.78× | Stayed W153 |

All runs started at W1 on the same profile with 3× selected and the opening Stone stand skipped. Each used Retire during combat. Slotbound handled reporting. The last three rows used test builds with 1/60 s steps during acceleration. They left the battle speed getter and core card timestamps untouched. The final two accelerated preparation only, with the game's original frame time in battle. These variants are not launcher options.

The wave sequence, HP, input order and score were internally consistent. After the uninterrupted W154 test, the personal best still read W153 on the results board and after restarting Slotbound. Draws varied and the results screen gave no reason code. The observations do not identify a leaderboard rule.

### Results below the personal best

Normal controls later recorded a public best of W969 while the local best remained W1540. Three subsequent runs used Fast controls on the same profile with 3× selected. Each won nine battles and retired during W10 for 1,000 points. The public best stayed at W969.

| Update clock | Prep | Elapsed in battle | Battle clock | Total played | Result panel |
|---|---:|---:|---:|---:|---|
| Original | 167.3 s | 26.4 s | 68.9 s | 193.7 s | Existing rank |
| 100× target | 4.9 s | 2.9 s | 68.6 s | 7.8 s | Not ranked |
| 100× repeat | 5.3 s | 3.1 s | 69.1 s | 8.4 s | Not ranked |

W10 reproduced the display difference. The existing rank alone cannot confirm acceptance of a lower score. The panel displays **Not ranked** for several states. On the repeat, the client changed from `sending` to `not_ranked` with no explanation.

### Which clock advances

Slotbound keeps separate session, preparation and combat times. In isolated W1 tests, the player waited about two real seconds before battle without issuing any actions. The session timer advanced by 2.00 s with Normal controls, 2.01 s with Fast controls, 200.90 s with whole-game acceleration and 199.90 s with preparation-only acceleration. In each case the timer increment matched the sum of the time steps passed to the game's update function.

The saved run report updated its elapsed time at settlement. For example, after the preparation-only W1 test it recorded 3.2 s of preparation and 2.9 s of combat, while the session timer showed 216.17 s. This difference can arise before the first battle. The short tests ended locally without submitting a result.

On an idle W1 board, the player alternated between original updates, a 100× target and original updates. Over three intervals of about 1.5 real seconds each, the session timer advanced by 1.51 s, 150.00 s and 1.51 s. Starting with accelerated updates gave 150.80 s, 1.50 s and 150.00 s. In separate tests with the pause menu open before Retire, the combat clock stopped while elapsed battle time continued to accumulate.

In an isolated 100× run through W20, the session timer reached 1,080.18 s and the report recorded 17.85 s of play. All 40 battle boundaries matched an independent elapsed clock. Subtracting timestamps rounded to tenths of a second reproduced every preparation and battle duration. This can produce a zero duration for a short interval. Both accelerated W10 reports above had positive durations for every battle.

### Local report checks

Across 18 completed reports, 3,493 wave entries and 115,344 input events passed checks for battle starts, event order, HP continuity, elapsed totals and score arithmetic. Re-encoding the saved reports with Slotbound's JSON encoder preserved all 181,100 scalar values and their types. These local checks did not observe the network requests or establish why a run received its rank status.

## Experimental acceleration

For timing experiments, use `-Speed 100` to target 100× or supply another integer above 1. The target includes the selected battle speed. Actual throughput depends on the workload. Use `-Speed 1` for a normal-speed baseline.

The [update loop](../../lua/adapters/Watch/80_clock.lua) runs multiple game updates between draws. Bare `-Speed` removes the numeric target and uses the time available until the next draw. Both paths yield after roughly 30 ms of update work or sooner at a screen transition or battle settlement. A single expensive update can exceed that budget. F8 stops acceleration. F9 resumes without catching up.

The maximum setting uses the same combat step rules as a target of 100× or more. Larger steps can change random draws and combat outcomes. The measurements below used explicit clocks.

The [clock](../../lua/adapters/Watch/80_clock.lua) samples Hammer and Nudge at 60 Hz in game time. It lets the active core card use elapsed game time for its reveal. The renderer still finishes each card and the selection still needs a receipt.

Combat begins with small steps. After W150, the clock checks living enemies before every large update. It ignores detached souls because they cannot attack.

- **Bosses** need Blind even while stunned. The shortest remaining Blind on any boss limits the next step. Ordinary summons can be covered by either Blind or stun. Gatekeeper waves require Blind on every enemy.
- **Boss timing** uses a 1/60 s step below two seconds of coverage, 3/60 s below four, and 0.1 s thereafter. Extra 2× and 3× multipliers require at least eight and twelve seconds respectively.
- **Ordinary groups** keep the crowd rule. From W1001 a single enemy with less than one second of both Blind and stun brings the step back to 1/60 s.

The clock only changes the next update. Slotbound decides every hit and outcome. See the [follower protection comparison](../policy/Equipment.md#protecting-followers).

## Continuous run

The [wave records](../../output/stage1-27477013/expeditions/continuous_run.csv) follow one uninterrupted Stage 1 Endless start on build 27477013. The visible game used Watch at a 100× target with the 3× battle setting. It began at W1 with the starting profile's upgrades on an isolated copy. The test harness recorded events, disabled saving and reporting, and set a stopping wave. The observer used the player assembly available for that test. There were no supplied combatants or skipped outcomes. This timing test does not measure Steam submissions or normal save writes.

**W1–1000 took 1 h 00 min 24 s**, including startup. Every wave had one battle request, one victory event and a settlement at 7 HP. There were zero breaches and zero shield uses. The paid lineup had a fallen fighter at six settlements. The count covers the state at settlement, so a fighter who revived earlier does not appear in it.

* 63,776 accepted actions included 22,170 individual intakes. The median wave took 3.53 s and the 95th percentile took 5.50 s.
* Combat advanced 190,522 battle seconds in 2,759 wall seconds, averaging 69.05×. Preparation took another 861 s. The session passed W408 at 15 min 46 s.
* Phantom arrived at W5 and the recruiting Seraph at W11. Four followers entered at W58. All eight target cores were equipped by W75. The first paid shop redraw was at W76. The fixed eight items reached their purchase caps by W166.
* All six support archers met their training targets by W426. Phantom reached Earthquake 5 at W501. W1000 entered with Phantom, seven Seraphs and four followers. The lead Seraph was LV59,551.

The same start cleared **W1270 in 1 h 28 min 47 s** at 7 HP. Eclipse entered at W1003 and completed training at W1095. Frankenstein entered at W1096 and reached Blind 5 and Earthquake 5 at W1134. Five support archers remained. The run recorded 81,842 accepted actions through W1270. This includes 28,419 individual intakes. No shield was spent and no enemy breached the base.

| Gatekeeper | Battle s | Wall s including prep | HP left at the overtime cap | Recruits' share of boss hits by damage |
|---|---:|---:|---:|---:|
| W1000 | 364.70 | 5.12 | Already dead | 99.999985% |
| W1150 | 408.19 | 5.55 | Already dead | 99.999973% |
| W1200 | 420.22 | 5.66 | 16.47% | 99.999992% |
| W1250 | 451.47 | 5.93 | 66.32% | >99.999999% |

In W1200–1270, 36 of 71 fights lasted past the overtime cap. Of 912.5 battle seconds beyond it, about 613.3 seconds fell in the final single-target intervals. The estimate ends at the last living sample of the final enemy. It starts at the latest of the cap, its first sighting and any other enemy's last sighting alive or attributed hit. Sampling and settlement make this approximate. The enemy count at the cap excludes later spawns.

**W1271 remains unresolved.** The [last observations](../../output/stage1-27477013/expeditions/unfinished_1271.csv) show four living recruits at 212.59 battle seconds and none at 412.77. At 612.81 s two enemies remained. Their centers stayed about 62–63.5 units apart in the remaining samples, outside the [measured Transfer range](Strategy.md) of 36. Over the next 4,005 battle seconds the Orc Berserker lost only 0.0010 percentage points of HP and the Orc Axe Raider about 0.000019. The observer ended the test after 4,500 battle seconds with no living follower in the preceding 1,000. The visible player [warns about stalled damage](../Player.md#if-a-battle-stops-progressing) and keeps fighting. A real run can stall with living archers but insufficient damage. Neither a defeat nor a clear was recorded. The 68 pending actions and partial battle time are excluded.

The table joins each admission to its battle event, timing, action counts and settlement by wave. Boss HP is measured after opening effects. The damage columns start at W950 and use positive damage callbacks on tracked enemies with overkill subtracted. The boss column excludes other targets. The recorded shares measure attributed hit amounts and can differ from the change in floating-point HP. Empty cells indicate unavailable or inapplicable measurements. The follower DPS estimate divides entry ATK by attack period and sums across recruits before defense and uptime.

## Late-wave timing

The [per-wave table](../../output/stage1-27477013/expeditions/late_game_timing.csv) covers two isolated starts on build 27477013. Both used the visible game with a 100× target and the native 3× setting. Preparation, spins, training, menu decisions, recruitment, combat and settlement ran in the game. Both starts supplied eight paid units, four previously recruited enemies, the initial levels, equipment, map and economy. They do not establish a W1 clear.

The first lineup used Rapid Fire Manual and Earthquake 1. It won W1300–1351 in 433.98 seconds with 7 HP. We stopped W1352 after all four followers had fallen and the last two enemies were barely losing health. The last full sample is a lower bound on elapsed time. Exclude that row from win and defeat counts.

The second lineup used Scatter Scope and Earthquake 5 on the six support Seraphs and Phantom. It cleared all 151 waves from W1300 through W1450 with 7 base HP in **27 min 39 s**. The median wave cost 8.90 s, the 95th percentile 22.28 s, and median preparation 0.94 s. Combat advanced at 78.24× overall. This run still carried Healing Spring. See the [item review](../policy/Equipment.md) for its replacement. The runs had independent draws and did not face the same W1352 enemies.

| Waves | Median prep s | Median total s | Mean total s | Slowest s | Median game s |
|---|---:|---:|---:|---:|---:|
| 1300–1324 | 0.94 | 6.75 | 6.87 | 8.69 | 494 |
| 1325–1349 | 0.91 | 6.97 | 8.80 | 25.31 | 497 |
| 1350–1374 | 0.93 | 7.52 | 8.65 | 21.33 | 533 |
| 1375–1399 | 0.94 | 9.24 | 12.02 | 55.28 | 723 |
| 1400–1424 | 0.98 | 10.54 | 13.01 | 32.33 | 817 |
| 1425–1449 | 0.95 | 15.48 | 15.82 | 29.98 | 1,209 |

The four Orc Arch Shamans show the effect of running out of overtime growth. The damage multiplier reaches 1 billion after about 415.65 battle seconds. At the same recruit age, attack grows by 1.018 per wave against 1.036 for enemy HP. The ratio doubles about every 40 waves. Recruits delivered over 99.99% of the logged damage to each of these four bosses. A flat damage bonus buys time and leaves the growth rates unchanged.

| Gate | Total wall s | Game s | Boss HP left at cap | Game s after cap |
|---|---:|---:|---:|---:|
| W1300 | 6.75 | 507.6 | 83.26% | 92.0 |
| W1350 | 9.00 | 745.1 | 94.93% | 329.5 |
| W1400 | 15.02 | 1,277.5 | 97.96% | 861.9 |
| W1450 | 29.24 | 2,699.3 | 99.27% | 2,283.6 |

Grimwolf Orc waves can also cost real time while adding less to the battle clock. At W1390 the run saw 87 enemies including summons and spent 55.28 s on the wave. At W1420 it saw 115 enemies and spent 32.33 s. The least protected enemy constrains update size, and each update processes more actors. In the [detached comparisons](../../output/stage1-27477013/expeditions/late_comparisons.csv), accelerating past up to three uncovered enemies cut one W1390 host time from 28.60 to 23.18 s but increased game time with at least one uncontrolled enemy from 418 to 1,011 s. That risk is excluded from the player.

For three-card core offers, measure from the first observed hand or accepted redraw to the first selection, redraw or skip request. The median fell from 1.067 s over 13 offers to 0.051 s over 31 offers. A further 44 offers during the revised late start had a median of 0.048 s. Every card still completed its reveal before selection.

The CSV uses native settlement duration, preparation and battle wall clocks and first observed boss HP at or after 415.7 game seconds. Follower minima use living actors from periodic observations plus available loss events. A recruit can lose its roster index but remain alive until settlement. The earlier run has coarser sampling. A base HP of 7 can coexist with individual ally deaths.

## Historical fixed-step experiments

The [isolated contacts](../../output/stage1-27477013/experiments/pauses-27477013-29b8bba929af/pauses.json) pair normal skills with disabled casting at W1 and W1000. Blood Price and Blood Rampage each caused five stopped updates per cast. Condemning Strike, Assault Strike and Frenzied Assault caused four. Judgments Radiance caused seven. None of the muted contacts stopped the clock. A shorter duration alone cannot establish the cause in older runs.

The combined Vanguard and Pivot collector supplies one 1/60 second update at a time and records the hit stop timer before and after each stopped update. [Verification](../../autobound/campaign/battle_clock.py) checks that the timer counts down to zero, the normal increments are 0.95/60 and the intervals sum to the duration reported by the game. Unexplained clock changes on a win fail the check. Older expeditions retain their original checks.

**The expedition runs without a frame wait.** Slotbound's private battlefield receives one 1/60 second update at a time. The in-game 1×, 2× and 3× button and the measured ratio of battle time to wall time are different quantities. The button can request more work per update. Only a shorter wall time for the same work helps reach W1000 sooner.

### Expedition timing

The verified Hammer 947 clear spent 15,524.57 of 15,604 seconds in combat. The 4,232 paid and free spin actions took 60.85 seconds. At a fixed 1/60 input step the whole attempt averaged 12.04×. Reaching 100× with those outcomes would take roughly 6,595 battle updates per second, up from 764.

Endurance 6101 reached the same W1000 boundary in 13,784.32 seconds, or 3 h 49 min 44 s. Combat used 13,682.12 seconds (99.26%). Spins took 69.95 seconds. Removing every noncombat delay would save at most 102.20 seconds in this simulator. A visible session includes the game's actual animations and input delays.

The same run completed W1400 in 7 h 30 min 54 s. The W1400 gate alone took 1,528.31 battle seconds and 96,525 updates. Enemy HP continues to grow faster than a fresh recruit's attack. The overtime multiplier reached its ceiling during the W1200 gate. [Observed gate times](../../output/stage1-27477013/expeditions/endurance_timing.csv) show why even uninterrupted victories do not demonstrate unlimited play. Watch leaves the native speed selector untouched.

| W1–1000 only | Hammer 947 | Endurance 6101 |
|---|---:|---:|
| Wall time | 4 h 20 min 04 s | 3 h 49 min 44 s |
| Battle clock, seconds | 187,870.54 | 180,705.93 |
| Updates | 11,865,508 | 11,413,096 |
| Updates per combat wall second | 764 | 834 |
| Overall speed | 12.04× | 13.11× |
| Battles with reported ally deaths | 46 | 90 |
| Total reported ally deaths | 56 | 99 |
| Base HP lost | 0 | 0 |

The second run was 30 min 20 s shorter on the host. Its battle clock was only 3.8% shorter. Faster updates also mattered. The higher number of ally deaths deserves attention even though both bases stayed intact. This comparison changes machine, policy, draws, gear and computer load together. It cannot measure the isolated benefit of buying Burning Heart.

Run `python -B -m autobound expedition-store --progress $dest` against a capture in progress. The `throughput` section covers only the fully written wave records. It excludes launching the game and reading the files back. For verified results see the [campaign report](../../output/stage1-27477013/expeditions/Results.md#elapsed-time).

| Metric | Meaning |
|---|---|
| `elapsed_s` | Wall time to the last complete wave, including earlier logging and other overhead |
| `battle_s` | Sum of the game's own reported encounter durations |
| `combat_wall_s` | Host seconds spent in the admission, combat and wave-end handler |
| `spin_wall_s` | All spin requests, stops, payouts and continuations timed inside the spin handler |
| `other_wall_s` | Remaining preparation, transition, reporting and other costs |
| `total_x` | Battle seconds per wall second including noncombat work |
| `combat_x` | Battle seconds per wall second in combat alone |
| `required_ticks_per_second` | Required combat throughput at unchanged battle outcomes, update count and noncombat costs for the stated overall target. Null when the remaining budget is zero or negative. |

The update budget for a 100× overall target is `total updates / (battle seconds / 100 − noncombat wall seconds)`. A budget is an estimate of the required performance, not a speed control. The game's duration, number of actors and clock adjustment can change from one wave to the next.

## Try an experimental start from W1

Use `-Study sprint` with one `hammer` or `seek` start, a public label, a horizon through W1000 and an explicit clock. This uses the normal purchases, transfers, spin times, status checks and combat receipts. Only the battle clock changes. The example below requests the normal 3× level on a detached battlefield.

```powershell
$dest = Join-Path $env:TEMP ("autobound-sprint-" + [guid]::NewGuid().ToString("N"))
.\scripts\Capture.ps1 -Study sprint -RunSpec 'hammer:947:25' -BattleClock 'native:3' -OutDir $dest
Get-Content -Raw (Join-Path $dest sprint.json)
```

Read `native_levels_match` and the recorded per-wave clock in `sprint.csv` before interpreting the ratio. Use `get:8` for the upgrade getter experiment or `step:8` to send 8/60 second for each battle update. These interventions need separate measurements. Even a sprint that reaches W1000 is excluded from campaign totals. The ordinary expedition reader checks the winning clock at 0.95/60 second per update on this build. A loss can trigger accelerated cleanup.

## Compare clock paths in isolation

This experiment uses the [supplied W581 roster](Strategy.md#build-the-five-prism-roster) on map 42, without followers at admission. The 101 bodies, gear and wave jump are intentional. Nothing in this experiment counts toward a continuous clear. Close the game before launching. Use the same requirements as [private expeditions](../Expedition.md#make-another-private-capture).

```powershell
$dest = Join-Path $env:TEMP ("autobound-tempo-" + [guid]::NewGuid().ToString("N"))
.\scripts\Capture.ps1 -Study tempo -OutDir $dest -TempoWave 581 -TempoSpec 'get:1,get:1,native:2,native:3,get:3,get:8,step:3,step:8,step:12,profile:1'
Import-Csv (Join-Path $dest timing.csv) | Format-Table mode,rate,selected_level,ticks,inner_updates,clock_x,wall_s,victory,identical_observations
```

Each trial rebuilds the same recipe and restarts its public draw generator. The first two entries must be `get:1,get:1`. This tests whether the reference observations repeat. Use `-AssembleOnly` with a new destination for a preflight without launching. The expedition mode rejects these clock settings.

| Setting | Intervention |
|---|---|
| `native:2` or `native:3` | Request the corresponding speed level on the detached field. Read back the selected level and count recursive updates. The study never calls the menu preference setter. |
| `get:8` | Return 8 from the upgrade speed getter and keep the original input step. Count reads. |
| `step:8` | Send 8/60 second per battle update. Leave the getter at 1. |
| `profile:1` | Take LuaJIT samples, if supported, without changing the step. Exclude this arm when ranking speeds. |
| `jit:1` | Enable the compiler during combat, restore its previous status on return or error and retain the 1/60 input step. Start the timing study with three `get:1` controls to measure two warm repetitions. |

`get` and `step` accept factors from 1 through 100 with up to six decimal places. A factor is an input to an experiment. Large steps can change movement, cooldowns, procs, late damage, reward amounts and even survival. Do not use those runs to certify an expedition.

Check `level_matched`, the two control records, participants, foes, outcome, base HP, damage, exposure, draw counts and intermediate clocks. `same_result_wall_gain` compares wall time only for the same recorded start, foe attributes, victory or defeat, breaches and ending HP. `identical_observations` is stricter and requires matching all recorded battle data and sampled clocks, except host time and memory. Neither test observes every hidden state. A much shorter defeat offers no evidence of faster successful play.

`timing.json` includes profiler summaries. Raw streams can be preserved separately with `python -B -m autobound tempo $dest --archive`. Pass a preserved study path to `python -B -m autobound tempo $path --replay` to verify the source hashes and reproduce its outputs offline.

## Results on build 27477013

The [clock experiment](../../output/stage1-27477013/experiments/tempo-27477013-7958b69d8329/timing.csv) changed the getter or input step. A numeric level alone failed the game's level readback. The [second experiment](../../output/stage1-27477013/experiments/tempo-27477013-6b2817346bf5/timing.csv) set both the enabled flag and level on the detached battlefield. It confirmed both button levels and restored both fields. No preferences were written. The first reference differed from the two subsequent controls. The two warm observations agreed.

| W581 condition | Outer updates | Getter reads | Battle s | Wall s | Ratio | Draws |
|---|---:|---:|---:|---:|---:|---:|
| Warm control, second experiment | 25,115 | 25,115 | 397.65 | 22.76 | 17.47× | 41,063 |
| Native 2 | 12,708 | 12,708 | 402.25 | 12.89 | 31.21× | 32,526 |
| Native 3 | 8,379 | 25,115 | 397.65 | 22.76 | 17.47× | 41,063 |
| JIT, two repeats | 25,115 | 25,115 | 397.65 | 21.92–22.04 | 18.04–18.14× | 41,063 |
| Getter 3, first experiment | 7,801 | 7,801 | 383.55 | 8.75 | 43.84× | 30,914 |
| Getter 8 | 2,965 | 2,965 | 392.86 | 3.60 | 109.27× | 20,879 |
| Input step 8 | 4,068 | 4,068 | 386.46 | 4.66 | 82.95× | 27,754 |
| Input step 12 | 4,069 | 4,069 | 386.56 | 4.74 | 81.48× | 28,896 |

Native 3 issued 25,104 nested updates. Its battle duration and draw count matched the warm controls, while the outer timestamps changed. Native 2 changed deaths and draws. Both input steps 8 and 12 advanced the encounter by 0.095 seconds per update. Both compiler trials matched the warm observations and saved about 4% of wall time. A single supplied fight cannot establish general equivalence.

Three isolated W1 starts used Hammer 947 and a W25 horizon. [Reference](../../output/stage1-27477013/experiments/sprint-27477013-b929e4eabaec/sprint.csv) and [native 3](../../output/stage1-27477013/experiments/sprint-27477013-56ccd86d6439/sprint.csv) won all 25 at 29.37× and 37.84×. Different opening traits and battle lengths prevent a speedup estimate. [Getter 8](../../output/stage1-27477013/experiments/sprint-27477013-d8f0836d0bb5/sprint.csv) shared the first two units and traits with native 3. By W1 settlement its public draw count already differed. It lost W8, W9 and W10. The recorded 325× includes long losing battles and cleanup. Keep exploratory clocks outside the campaign evidence.
