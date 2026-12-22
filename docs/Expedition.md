# Stage 1 Endless from an empty roster

Read the [run report](../output/stage1-27477013/expeditions/Results.md) for outcomes and the [start index](../output/stage1-27477013/expeditions/attempts.csv) for the complete denominator. These are private runs on Steam build 27477013. A continuous clear requires reaching the end of W1000 by following the result of every previous wave. A perfect clear also requires **1,000 victories and no recorded drop in base HP**. Check all three columns `continuous`, `clean` and `all_won`.

## What the simulation does

The [Endurance policy](../lua/policy/Endurance/10_policy.lua) uses the combined Vanguard and Pivot decisions with three changes motivated by the opening traces and [damage tests](Effects.md).

* After obtaining Overlord, pursue Lv3 when two archers already have both control marks or W90 has arrived. Lv2 caps the team at three followers. Lv3 allows four. The first D still follows the original Pivot prerequisites.
* Reserve space for Sturdy Fist, Archer Manual, Decoy Dummy and Burning Heart. Leave the other four slots flexible. Only buy Burning Heart after W100 with four followers, four archers with both marks, Overlord 3 or better and no recent warning from the paid formation. It gives up 20% of paid HP. The timing rule is a hypothesis to test in a continuous run.
* From the W150 door with that complete formation, rank Core, Gold and Essence doors by enemy HP divided by the sum of the offered ATK and the smallest ATK among those doors. This models half the output coming from fresh followers. Count each host once. Retain the original reward priorities before that point. The Python audit recomputes the choice from the catalog.

Only `endurance` accepts horizons through 9999. The default battle budget for that policy is 600,000 fixed updates. Use a new path, for example `.\scripts\Capture.ps1 -Study expedition -RunSpec endurance:6101:1500 -OutDir $fresh -TimeoutSeconds 72000`. A requested horizon is a limit. Report the final settled wave and reason separately. A later loss or operator stop leaves a fully audited W1000 milestone intact. The three milestone fields refer only to W1–1000. A truncated file has no certified result.

See the [speed tests](Speed.md) for the difference between the in-game multiplier, time per update and wall time. Only the normal expedition clock is eligible for a clear.

The installed game supplies the rewards, changes to units, offers, combat and settlement. A temporary Lovely 0.10.0 collector enters through the LÖVE boot script. It constructs a detached Stage 1 run at the title screen. The experiment uses full research, difficulty 3, map seed 44, 550 Gold, 2 Essence, 7 base HP, eight paid slots, Merc Contract and two free core redraws. The first wave starts without units or gear. This setup does not measure the player's current unlocks.

The study temporarily directs the two public random functions to a LÖVE generator for one run. A draw label identifies its initial seed. Local caches, captured functions and iteration order can still change the result. Repeating a label does not guarantee a match. The policy can inspect the current reel strips and game objects. It cannot sample, rewind or choose a future draw. Consecutive waves cannot run in parallel because the next wave consumes the previous one.

The private clock feeds combat updates of 1/60 second. The game tracks its own encounter duration. A battle can take up to 108,000 updates by default. Slot animation, payout and cascade handlers use their tested update steps without waiting for a display frame. Hammer advances reels at 1/60 during manual stops. Preparation, spinning, combat, settlement and record writing have separate host timers. The internal battle-time ratio includes preparation when divided by total attempt time. Steam startup and the Python review are outside that time.

[The isolation code](../lua/capture/Lab/99_run.lua) suppresses achievement events, the Endless defeat recorder and the run reporter, and redirects discoveries for these private objects. The driver does not start a player run, read the player's roster or send a score. Normal Steam and game startup still occur. Only use a clean game folder and a title screen without an active loaded run. Preserve the old capture when collecting a new one.

## One wave

1. Check the previous settlement, identities, quest board, funds and available actions. Resolve pending classes and awakenings. Use eligible completed stone cards. Take a Merc Contract candidate when legal in W1–3 and buy from the offered shop.
2. Choose the next material from the live roster. Retain a matching low-level donor when affordable in slots. Spend it before the planned bet when legal. Resolve earlier capacity constraints first. An incidental earlier transfer can change the active Seal. Measure what the game actually applies.
3. Arm the available cores. Keep 200 Gold on top of the spin price for X2. A suitable Spore setup can move the intended bet to spin two. The game accepts or rejects each spin and resolves stages, payouts, incoming bodies and new offers. Record every rejection.
4. Allocate donors. Recheck the roster after each intake, class choice or awakening. Exclude followers from paid transfers. Count trait 14 as free and trait 32 as two slots when paid. Recheck the game's own count before battle. Position followers ahead of the paid fighters.
5. Request manual battle entry, check admission, advance combat and settle rewards. Follow the offered door after a successful boss from W40 onward. Preserve the results before opening the next wave.

W5, 15, 25 and later waves ending in 5 are Judgements. Every tenth wave is a boss. W100 and every 50 thereafter are gatekeepers. Both Judgement and boss defeats are terminal. Gate Recovery can heal earlier damage on a win. The shield can absorb a loss. Base HP is sampled at update boundaries, at settlement and around the reward callback. Ally deaths and hurt callbacks measure different events.

### Bounty attribution

Earlier captures label a battle credit by looking up the source's current position in the original entry list. A follower replacement can shift a paid fighter one place left during combat. On W89 of Endurance 6101, follower 1138 left and 1385 joined at tick 923. The label for slot 9 was follower 1323. Warrior 1366 moved from position 10 to 9, had the only +5 Bounty and recorded a kill.

The audit keeps the raw event and reports each inferred match in `audit.compacted_bounties`. This requires one observed replacement, the exact order after removing the old follower and appending the new one, a follower label at the shifted slot, one possible owner of that amount, a matching admission identity and enough kills to cover the payments. A second candidate or an unrelated change fails the check. The recorded amount, order of credits and final Gold must still match exactly.

New Endurance captures record the actor object at admission, the live roster identity, the slot, the update number and the amount for each credit. The identities must agree. A missing observation fails verification even if an older entry slot would have matched. The new observer is separate from the frozen 6101 collector.

## How the policy changes targets

The [policy](../lua/policy/Expedition/20_policy.lua) ranks the existing units each time. For the Hammer family its decisions are state dependent. These rows describe its priority order, so a new gap can move the team back to an earlier row.

| Situation | Target | Purpose |
|---|---|---|
| Foundation incomplete | W | Develop a carry, prefer Prism W and develop Phantom. The normal handover to archer training requires a ready carry at LV235 unless Seraph already leads. |
| Fewer than five qualifying archers or fewer than eight total Blind levels on them | A | Reserve Advanced and Rare archers and supply Blind. |
| Too few archers with Earthquake | W | Aim for four covered archers, or five before Seraph. Use Legendary W for the signature. |
| No Prism A | A | Secure the future recruiter. Save up to three Prism D donors subject to space before the recruiter arrives. |
| Overlord below 3 | D | Unlock the full four-follower capacity. |
| Majesty below 5 on Seraph or fewer than five covered archers | W | Keep a strong aura when ownership changes and improve coverage. |
| Combined Blind below 25 | A | Fill out control. |
| Overlord below 5 | D | Strengthen later recruits. |
| Targets satisfied | A | Reinforce the support line while continuing to feed the recruiter. |

A target is an intention. A fallback jackpot can pay a different symbol. Bloodline Seal needs a valid donor, and a spin can become unaffordable. A legal transfer on the first intake is more useful than a theoretical combination with no current source. The policy does not require any fixed list of items to be complete by a fixed wave.

### The eight preferred cores

| Priority | ID | Core | Role |
|---|---|---|---|
| 1 | 26 | Hammer of Fate | Request a real stop on each of three reels. |
| 2 | 07 | X2 | Pay for doubled grants when funded. |
| 3 | 15 | Bloodline Seal | Carry the effect of a qualifying absorption into the next spin. |
| 4 | 45 | Spore Shroom | Support the second-spin option. |
| 5 | 04 | Ban Stamp | Remove an eligible competing symbol. |
| 6 | 12 | Old Crown | Favor an available target symbol. |
| 7 | 22 | Wildcard | Increase opportunities for Joker substitution. |
| 8 | 27 | Witch's Torch | Offer another payout opportunity under its handler. |

The two pre-run rate-ups are 26 and 15. The adapter prefers shop item IDs 51, 25, 11, 02, 03, 07, 32 and 38, in that order, subject to inventory and price. IDs belong to separate namespaces. For example, item 07 is Dust Cloak while core 07 is X2. See the [English catalog](../output/build-27477013-a7026c71322c/index_en.json) for the installed definitions.

For a first reveal, the jackpot test permits at most one distinct non-Joker symbol on the nine cells. All Jokers cannot identify a target Prism. Require the actual grant and a non-Joker paying step. A crown icon acting as Joker is a wild cell. Old Crown is the separate favorite-selection core.

[The Hammer planner](../lua/policy/Expedition/24_hammer.lua) searches the three current circular strips. It groups equivalent windows by which cells match the target and which are wild. It requests the chosen stops through the game's own stop interface and records each tick, position and shift. Rotation can refresh cells. Compare the intended board with the reveal and count actual first-stage receipts separately. **The full strip is an internal observation. These results do not describe a screen-only player.**

## The transition

The reusable default keeps both owners when they fit. It channels Overlord, Majesty, Execute, Relentless and Transfer into Seraph. Level 4 Transfer remains useful for sparse targets. A single Phantom and a Seraph normally leave six paid support slots. Four followers can fight outside those eight slots. New follower IDs matter even when the count is already four.

The [W114 comparison](Evaluation.md#result-at-the-observed-w114-formation) found that both arms kept 7 HP for the next 38 fights. Retaining Phantom finished faster for every label and lost fewer other paid units. Keep him by default. The takeover in the successful route was a transfer of the damage role to followers, with both original owners still deployed.

The controlled comparison can remove Phantom at the first legal decision where the aura is protected. See the [fixed evaluation](Evaluation.md). The forecast includes the donor level, held imprint levels and rarities, Lunchbox if present, and Prism conversion only when Majesty is capped. It measures the change to the receiver's attack multiplier. It cannot account for losing a defender, retargeting, effective attack speed or how soon a replacement archer will arrive.

Count control before and after first contact separately. The post-contact gap counter measures ticks after the first Blind, stun or time stop when none was active. Blind can still allow a hit. A check that missed is different from a complete shutdown. At a single gatekeeper compare the logged follower share with logged follower damage divided by boss maximum HP. A callback stream can miss HP removal. Avoid assigning that residual to any actor. The [gate data](../output/stage1-27477013/expeditions/gates.csv) preserve both measures.

### The handover on Endurance 6101

This was one continuous start from W1 on Nudge. All 1,000 waves in the first interval ended in victory at 7 base HP. No shield was spent. These dates describe that draw. Use the actual roster, missing marks and equipment to decide when to move on.

| First observed | Field condition |
|---|---|
| W8–19 | Hammer equipped at W8. Phantom entered at W11. Seraph joined at W15, when Phantom had reached LV95. Phantom reached LV235 by W19. |
| W42–53 | Phantom reached LV680 at W42. Overlord and the first two followers arrived at W53. |
| W98–147 | The first archer with Blind and Earthquake entered at W98. Overlord 3 and four followers followed at W111. The second and third dual archers appeared at W122 and W147. |
| W161–191 | Five dual archers at W161. Overlord 5 at W169. Six dual archers and Burning Heart at W191. |
| W195–300 | W195 was the last change to any imprint in the first thousand waves. W300 was the first gatekeeper on which followers supplied a majority of recorded damage. |
| W1000 | Seraph LV58,365, Phantom LV1,743 and six High Elves at LV16–27. All six had Blind 5 and Earthquake 1. Four followers recruited at W987, W988, W993 and W996 supplied 99.99932% of recorded gatekeeper damage. |
| W1400 | Seraph LV83,627 and Phantom LV2,345 still shared the field with the same six High Elves. The four followers had joined at W1383, W1387, W1396 and W1399. Base HP remained at 7 with no shield activation in 1,400 victories. |

At W1000 Seraph had Transfer 4 and Majesty, Relentless, Execute and Overlord at 5. Phantom kept Transfer 5, Majesty 1, Earthquake 1, Lifesteal 5 and Volley 5. No absorption of Phantom was needed. The two successful starts share some follower timings, but their draws, machine choices and training paths differ. Compare [elapsed times](Speed.md) separately from the damage shares.

The final imprint change on this run occurred at W195. The next 27,259 intakes mostly funded Seraph's growth. The later [supply policy](Menus.md#after-recruitment) targets a missing mark on each retained archer before converting surplus units. It was tested separately. The frozen expedition preserves its original decisions and the operator stop during W1401.

## Verify the package without launching Slotbound

Use Python 3.11 or newer from the repository root. All Python commands use the standard library. The optional LuaJIT checks load the matching installed `lua51.dll` into a new state. Only the checked-in policy and verifier execute there. Observations enter as typed values. No code from a recorded run is executed.

```powershell
python -B -X utf8 -m autobound check-release
python -B -X utf8 -m autobound expedition-store --replay .\output\stage1-27477013\expeditions
```

Add `--require-lua` to require the installed LuaJIT DLL and `--require-perfect` to fail without an all-win, zero-base-loss W1000 path. Supply `--library` for a nonstandard game directory. The package lacks the separate sixteen-label historical mechanics capture used by two integration classes. The checker prints their counts. With an accepted pair, specify `AUTOBOUND_MECHANICS` and use `--require-history`. The checker reruns the accounting and reproduces the aggregate outputs in a temporary folder.

The [Lua replay](../autobound/policy/policy_replay.py) checks supported Hammer-family observations against the shared decisions. It reconstructs the roster before each transfer and uses receipts only after choosing. It checks selected core activations, choices, available recorded Omen hands, draw plans and positioning. Earlier captures lack the Omen cards, so these hands cannot be recomputed there. This test does not replay combat or prove every unobserved action would have been accepted.

## Make another private capture

Use Windows PowerShell 7.2+, Git and a running Steam client with Slotbound closed. The launcher pins the Lovely ZIP and DLL digests. It refuses to replace an existing loader. Each destination must be new. The study overlays only working copies of two Lua files and preserves the original lab used in earlier tests. An assembled capture is a diagnostic artifact. Never package its DLL or player files.

```powershell
$dest = Join-Path $env:TEMP ("autobound-" + [guid]::NewGuid().ToString("N"))
.\scripts\Capture.ps1 -Study expedition -RunSpec 'hammer:947:1000' -OutDir $dest -TimeoutSeconds 86400
```

Use `-AssembleOnly` with a different fresh destination to build the Lua collector without launching or staging the loader. The preflight checks the policy, horizon, game fingerprints, known catalog and syntax using the installed LuaJIT. It checks the frozen schedule against its file hashes. Use `verify:137:25` for an early comparison against the reference Nudge path. Use `(Get-Content -Raw .\config\evaluation.json | ConvertFrom-Json).opening` as the RunSpec for the fixed W151 comparison. The reference and paired schedules are separate studies.

While a study is active, run `python -B -m autobound expedition-store --progress $dest` from another shell. The last incomplete line is ignored. A prefix cannot certify a clear. A deliberate cancellation can be requested with an empty `capture\mods\stop.txt` in that capture. It records the incomplete trial as unresolved. A partial run cannot be resumed. After exit, confirm that Slotbound closed and the verified temporary loader was removed.

```powershell
$root = '.\output\stage1-27477013\expeditions'
python -B -X utf8 -m autobound expedition-store --archive $dest --out $root
python -B -X utf8 -m autobound campaign-report --root $root
python -B -X utf8 -m autobound policy-replay $dest
```

Archives are keyed by the complete event stream. Each contains the original data tables, collector, input hashes, event stream, final envelope, independent review and per-wave CSV. The campaign report reconciles the archive before aggregation. Never combine two prefixes to claim a run or pool incompatible builds.

## When Slotbound updates

1. Keep the prior catalog and archives. Use a fresh catalog capture with [the export procedure](Catalog.md) and compare the four game file hashes and catalog tables. The expedition checker rejects an unknown build or changed catalog. One legacy duplicate index entry, `module_tables → src.game.awakening → valuesV10`, is omitted from the secondary comparison. Named awakening arrays and raw tables are preserved.
2. Inspect additions, missing IDs, grade signatures, item costs, slot counts, upgrade effects and event order. Check the changed Lua bindings before use. A newly exported definition does not establish behavior.
3. Recheck the short reference, an ordinary loss, a sudden-death boundary, promotions, a manual Hammer stop, a follower replacement and a gatekeeper on the new build. Record the first difference and keep old evidence separate.
4. Freeze a new policy and a separate draw schedule before rerunning the long route. The current thresholds and timing measurements belong to this tested build.

## Avoid a stalled Earthquake order

On the fifth original Hammer attempt, the first Earthquake reached the S09 carry at W13. Absorbing that body did not copy its Earthquake. By W42 Phantom had passed LV680 without one. The original policy required an Earthquake on Phantom to begin archer donations and had already switched ordinary training to Seraph. Legendary W #456, #666, #699, #1250 and #1287 filled Seraph's Earthquake instead. Three more (#1504, #1675 and #2225) converted after the cap. None reached the five archers. The W order waited for four equipped archers before requesting D. The first HP drop came at W157, followed by defeat at W165 without Overlord.

The separate Pivot policy retains Hammer's opening and full clock. Once the first five archers have eight combined levels of Blind and Seraph is present, request D for the first Overlord before waiting for four area stuns. Give Legendary W to deployed archers that lack Earthquake, even when Phantom has none. After Seraph reaches Majesty 5 allow Phantom one backup copy. The policy assumes no duplicate aura bonus. A changed transfer can alter every later draw.

Use `-Study expedition -RunSpec 'pivot:1193:165,pivot:947:165'` with a fresh directory for the two development labels. The labels do not force the old supplies. The [Lua overlay](../lua/policy/Pivot/10_route.lua) loads only in an isolated Pivot study. [Offline tests](../tests/policy/test_pivot.py) reproduce the routing condition and check cross-policy separation, available slots and action identity.
