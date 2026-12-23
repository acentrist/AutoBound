# Measuring battle speed

## Visible player

Both launchers target 100× by default. Set `-Speed` to an integer from 1 to 1000. At 1, AutoBound leaves the update loop alone. At higher targets it calls the game's update function several times per draw and returns to the event loop after about 30 ms of work. The target applies to the total battle rate, including the selected in-game speed. Time spent rendering and waiting for new controls still counts toward real elapsed time.

The [clock](../lua/adapters/Watch/80_clock.lua) samples Hammer and Nudge at 60 Hz in game time. It lets the active core card use elapsed game time for its reveal. The renderer still finishes each card and the selection still needs a receipt. Combat begins with small steps. Later steps depend on the shortest remaining Blind or stun on living enemies, with stricter checks for Gatekeepers. The game decides every hit, death and outcome.

The console reports the last sampled combat time divided by real battle time. Preparation covers the interval from the preceding settlement to the next admission. It includes shopping, spins, selection and absorption. Menu startup is separate. F8 stops acceleration, and F9 starts a new time budget without catching up.

## Late-wave timing

The visible trial uses an isolated Stage 1 profile with real spins, transfers, menu choices, recruitment and battle settlement. It starts at W1300 with a supplied team. Each gatekeeper can outgrow the followers even when the player sustains its target speed. At around 415.65 battle seconds, overtime reaches its 1 billion damage multiplier limit. After the limit, a fresh recruit's attack grows by a factor of 1.018 per wave against 1.036 for enemy HP. Their ratio doubles roughly every 40 waves, assuming the same opponents, bonuses and recruit ages.

For three-card core offers, measure from the first observed hand or accepted redraw to the first selection, redraw or skip request. The original median was 1.067 s across 13 offers. With the individual reveal clocks accelerated, the median was 0.051 s across 31 offers. Selection still waits for Slotbound to finish revealing the cards.

## Historical fixed-step experiments

The [isolated contacts](../output/stage1-27477013/experiments/pauses-27477013-29b8bba929af/pauses.json) pair normal skills with disabled casting at W1 and W1000. Blood Price and Blood Rampage each caused five stopped updates per cast. Condemning Strike, Assault Strike and Frenzied Assault caused four. Judgments Radiance caused seven. None of the muted contacts stopped the clock. A shorter duration alone cannot establish the cause in older runs.

The combined Vanguard and Pivot collector supplies one 1/60 second update at a time and records the hit stop timer before and after each stopped update. [Verification](../autobound/campaign/battle_clock.py) checks that the timer counts down to zero, the normal increments are 0.95/60 and the intervals sum to the duration reported by the game. Unexplained clock changes on a win fail the check. Older expeditions retain their original checks.

**The expedition runs without a frame wait.** Slotbound's private battlefield receives one 1/60 second update at a time. The in-game 1×, 2× and 3× button and the measured ratio of battle time to wall time are different quantities. The button can request more work per update. Only a shorter wall time for the same work helps reach W1000 sooner.

### Expedition timing

The verified Hammer 947 clear spent 15,524.57 of 15,604 seconds in combat. The 4,232 paid and free spin actions took 60.85 seconds. At a fixed 1/60 input step the whole attempt averaged 12.04×. Reaching 100× with those outcomes would take roughly 6,595 battle updates per second, up from 764.

Endurance 6101 reached the same W1000 boundary in 13,784.32 seconds, or 3 h 49 min 44 s. Combat used 13,682.12 seconds (99.26%). Spins took 69.95 seconds. Removing every noncombat delay would save at most 102.20 seconds in this simulator. A visible session includes the game's actual animations and input delays.

The same run completed W1400 in 7 h 30 min 54 s. The W1400 gate alone took 1,528.31 battle seconds and 96,525 updates. Enemy HP continues to grow faster than a fresh recruit's attack. The overtime multiplier reached its ceiling during the W1200 gate. [Observed gate times](../output/stage1-27477013/expeditions/endurance_timing.csv) show why even uninterrupted victories do not demonstrate unlimited play. Watch leaves the native speed selector untouched.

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

Run `python -B -m autobound expedition-store --progress $dest` against a capture in progress. The `throughput` section covers only the fully written wave records. It excludes launching the game and reading the files back. For verified results see the [campaign report](../output/stage1-27477013/expeditions/Results.md#elapsed-time).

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

This experiment uses the [supplied W581 roster](Strategy.md#build-the-five-prism-roster) on map 42, without followers at admission. The 101 bodies, gear and wave jump are intentional. Nothing in this experiment counts toward a continuous clear. Close the game before launching. Use the same requirements as [private expeditions](Expedition.md#make-another-private-capture).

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

The [clock experiment](../output/stage1-27477013/experiments/tempo-27477013-7958b69d8329/timing.csv) changed the getter or input step. A numeric level alone failed the game's level readback. The [second experiment](../output/stage1-27477013/experiments/tempo-27477013-6b2817346bf5/timing.csv) set both the enabled flag and level on the detached battlefield. It confirmed both button levels and restored both fields. No preferences were written. The first reference differed from the two subsequent controls. The two warm observations agreed.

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

Three isolated W1 starts used Hammer 947 and a W25 horizon. [Reference](../output/stage1-27477013/experiments/sprint-27477013-b929e4eabaec/sprint.csv) and [native 3](../output/stage1-27477013/experiments/sprint-27477013-56ccd86d6439/sprint.csv) won all 25 at 29.37× and 37.84×. Different opening traits and battle lengths prevent a speedup estimate. [Getter 8](../output/stage1-27477013/experiments/sprint-27477013-d8f0836d0bb5/sprint.csv) shared the first two units and traits with native 3. By W1 settlement its public draw count already differed. It lost W8, W9 and W10. The recorded 325× includes long losing battles and cleanup. Keep exploratory clocks outside the campaign evidence.
