# Measuring battle speed

**The expedition runs without a frame wait.** Slotbound's private battlefield receives one 1/60 second update at a time. The in-game 1×, 2× and 3× button and the measured ratio of battle time to wall time are different quantities. The button can request more work per update. Only a shorter wall time for the same work helps reach W1000 sooner.

## Measure an actual run

Run `python -B expedition_store.py --progress $dest` against a capture in progress. The `throughput` section covers only the fully written wave records. It excludes launching the game and reading the files back. For verified results see the [campaign report](output/stage1-27477013/expeditions/Results.md#elapsed-time).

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
.\Capture.ps1 -Study sprint -RunSpec 'hammer:947:25' -BattleClock 'native:3' -OutDir $dest
Get-Content -Raw (Join-Path $dest sprint.json)
```

Read `native_levels_match` and the recorded per-wave clock in `sprint.csv` before interpreting the ratio. Use `get:8` for the upgrade getter experiment or `step:8` to send 8/60 second for each battle update. These interventions need separate measurements. Even a sprint that reaches W1000 is excluded from campaign totals. The ordinary expedition reader checks the winning clock at 0.95/60 second per update on this build. A loss can trigger accelerated cleanup.

## Compare clock paths in isolation

This experiment uses the [supplied W581 roster](Strategy.md#build-the-five-prism-roster) on map 42, without followers at admission. The 101 bodies, gear and wave jump are intentional. Nothing in this experiment counts toward a continuous clear. Close the game before launching. Use the same requirements as [private expeditions](Expedition.md#make-another-private-capture).

```powershell
$dest = Join-Path $env:TEMP ("autobound-tempo-" + [guid]::NewGuid().ToString("N"))
.\Capture.ps1 -Study tempo -OutDir $dest -TempoWave 581 -TempoSpec 'get:1,get:1,native:2,native:3,get:3,get:8,step:3,step:8,step:12,profile:1'
Import-Csv (Join-Path $dest timing.csv) | Format-Table mode,rate,selected_level,ticks,inner_updates,clock_x,wall_s,victory,identical_observations
```

Each trial rebuilds the same recipe and restarts its public draw generator. The first two entries must be `get:1,get:1`. This tests whether the reference observations repeat. Use `-AssembleOnly` with a new destination for a preflight without launching. The expedition mode rejects these clock settings.

| Setting | Intervention |
|---|---|
| `native:2` or `native:3` | Request the corresponding speed level on the detached field. Read back the selected level and count recursive updates. The study never calls the menu preference setter. |
| `get:8` | Return 8 from the upgrade speed getter and keep the original input step. Count reads. |
| `step:8` | Send 8/60 second per battle update. Leave the getter at 1. |
| `profile:1` | Take LuaJIT samples, if supported, without changing the step. Exclude this arm when ranking speeds. |

`get` and `step` accept factors from 1 through 100 with up to six decimal places. A factor is an input to an experiment. Large steps can change movement, cooldowns, procs, late damage, reward amounts and even survival. Do not use those runs to certify an expedition.

Check `level_matched`, the two control records, participants, foes, outcome, base HP, damage, exposure, draw counts and intermediate clocks. `same_result_wall_gain` compares wall time only for the same recorded start, foe attributes, victory or defeat, breaches and ending HP. `identical_observations` is stricter and requires matching all recorded battle data and sampled clocks, except host time and memory. Neither test observes every hidden state. A much shorter defeat offers no evidence of faster successful play.

`timing.json` includes profiler summaries. Raw streams can be preserved separately with `python -B tempo.py $dest --archive`. Pass a preserved study path to `python -B tempo.py $path --replay` to verify the source hashes and reproduce its outputs offline.
