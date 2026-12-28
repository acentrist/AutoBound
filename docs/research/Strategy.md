# Stage 1 Endless · How to turn enemy growth into damage

The [current formation](../policy/Lineup.md#after-recruitment) keeps Phantom, concentrates levels on a recruiting Seraph and protects four shared followers. After W1000, train [two Engineers](../policy/Lineup.md#two-engineers-after-w1000) for the equipment bonus. One rear Seraph uses Soul Split to create a second target for Transfer. After Phantom learns Chain 5, train the lead in Earthquake and the other control Seraphs in [Bash to suppress summons](Scaling.md#stopping-grimwolf-summons). See the [W1620–1622 combat test](Scaling.md#beyond-w1600) and the [earlier continuous run](Speed.md#continuous-run).

**Slotbound 1.0.5 · Steam build 27477013 · LÖVE 11.5**

**For the historical W1 route, see the [expedition guide](../Expedition.md) and [measured results](../../output/stage1-27477013/expeditions/Results.md).** This earlier combat study tested a supplied roster with one Seraph to recruit enemies and seven High Elves to disable them. A single Prism recipient can hold all five recruiting and finishing imprints. Four more Prisms become donors. The other seven fighters each use just two imprint slots.

The opening and the finish need different solutions. From W1, the best observed starting policy [concentrated levels on one fighter](Opening.md), eventually a Phantom. During the transition to the late team, protect the Seraph until it lands killing blows. Put the resulting followers in front on the next wave. They inherit enemy attack and use no paid slots. Keep replacing them as the waves rise. The most valuable scarce resource in this plan is a Prism **D**, which supplies Overlord.

## What the game actually did

| Team and test | Result in battle time | What was supplied |
|---|---|---|
| Five Prisms, W581 | Won in 400.17 s from zero followers. First recruit at 230.22 s. Kept four. No ally hurt events. | All bodies and gear. Skipped to this one wave. |
| Five Prisms, W1200 | Defeated the Orc Arch Shaman in 462.73 s. Four hits, all on followers before the first Blind. No ally deaths. | Same recipe. At W1199 the experiment forced contact and control with enemy HP set to one, yielding four followers. W1199 is excluded. W1200 used normal enemy HP, timing and actions. |
| 28 Prisms, W991–1001 | **11 consecutive wins**, 68.19 battle minutes, seven hits on followers and zero deaths. W1000 took 376.17 s. | Different roster. Jumped to W581, W811, W935 and W991. Kept the resulting followers and played every wave from W991 through W1001. |
| Five Prisms, earlier variant at W581 | Lost after 32.25 s, base HP 7 → 2. | Four Earthquake sources and three Bash sources alongside Blind. Several traits and training costs also differed. |

The three winning tests held base HP at 7. These were separate, detached Stage 1 experiments, with synthetic full research, map 42, and game callbacks for transfers, promotions, entry and combat. Combat fixtures started with Merc Contract (10). The eight-core funding experiments below were separate. Starting bodies were rank one with spawn options cleared. Promotion choices came from the offered hands. Public draw label 217 did **not** fix all traits across launches. Every roster position differed in at least one trait between the W581 and W1200 captures.

These supplied tests establish feasible combat states. Acquisition from W1 is measured separately in the expedition. No claim is made about other maps, an optimal roster, a leaderboard result or indefinite survival. No player history was used.

[W581 trial](../../output/stage1-27477013/tactics-27477013-3ea3e38f26fa/waves.json) · [W1200 timeline](../../output/stage1-27477013/gatekeeper-27477013-0551450716b7/timeline.csv) · [Pre-boss intervention](../../output/stage1-27477013/gatekeeper-27477013-0551450716b7/setup.json) · [Consecutive waves](../../output/stage1-27477013/strategy-27477013-0552ce0167e9/waves.csv) · [Comparison](../../output/stage1-27477013/outlook-27477013-de8b9ce659d5/guide.md)

## From the opening to the late team

The archived W1 panel contains 64 starts with two shared labels across 32 policies. Only the two focused W paths reached W90 without defeat. Each won all 90 battles, kept 7 HP and obtained eight or nine W Prisms. No path supplied a Prism A or D. Even with perfect storage, neither surviving path supplied the 42 Advanced A required below. An intermediate [six-archer allocation](Opening.md#use-surplus-w-to-train-six-archers) reached the material and level thresholds for Bash 5 and Earthquake 1 on both streams while excluding all reserved donors. Its combat performance is unknown.

While aiming for W, [ban S before A](Opening.md#change-the-ban-while-farming-w) when both are visible and Blind is still needed. This preserves the modeled direct W jackpot chance. Look for a spare Normal D and an opening for a target change before filling the last paid slot. The [two decision points](Opening.md#when-to-try-a-different-symbol) show the actual prior receipts and next visible grids. The W1 paths, the W41 funding tests and the supplied late teams are separate experiments.

## Build the five-Prism roster

Follow the first promotion branch in the supplied recipe. The table gives the actual order of imprint transfers. A letter is the donor symbol. A number after an imprint is its level. Each direct donor adds one level to its own signature.

| Recipient | Transfers per recipient | Final leveling step | Result |
|---|---|---|---|
| 1 × Prism A → **Seraph A09** | 3 Prism D → Overlord 3, 1 Prism W → Majesty 1, 4 Normal M → Transfer 4, 5 Rare D → Execute 5, 5 Normal D → Relentless 5 | Convert 5 Normal H after filling the slots | LV29, 23 donors |
| 7 × Advanced A → **High Elf A03** | 5 Advanced A → Blind 5, 1 Legendary W → Earthquake 1 | Convert 4 Normal H after filling the slots | LV15, 10 donors each |

The bill is **101 bodies** including the eight recipients and 93 donors. Totals are 1 Prism A, 3 Prism D, 1 Prism W, 42 Advanced A, 7 Legendary W, 5 Rare D, 5 Normal D, 4 Normal M and 33 Normal H. The H transfers supplied two unit levels each while preserving the chosen signatures. Other sources of levels could change this bill.

The test used eight paid slots at entry. It briefly held nine bodies during preparation and consumed a donor before admission. A donor kept across a battle needs paid space. If relying on Bloodline Seal, delay filling the last paid slot or obtain the donor within the next wave. Lock reserved donors against bulk consumption.

**Positioning.** Put followers ahead of the archers. The experiment placed the Seraph in the first archer column, with two High Elves alongside it, three in the next column and two at the back. In Stage 1 test coordinates the archer columns were x = 362, 317 and 272, with y = 176, 209 and 242. Followers started at x = 390 and the decoy spawned ahead. This describes the tested layout. Alternate placements have not been ranked.

**Supplied equipment.** Dust Cloak 07 L3, Archer Manual 32 L3, Rapid Fire Manual 38 L2, Necklace of Unity 44 L1, Hunting Mask 53 L1, Sturdy Fist 01 L3, Burning Heart 48 L1 and Decoy Dummy 51 L2. Total list price was 77 Essence. No shop purchases were required in these combats. The decoy and protection against early ranged hits are plausible insurance before the first disabling effect. The tests did not isolate the value of each item.

[Full recipe and prices](../../output/stage1-27477013/tactics-27477013-3ea3e38f26fa/training.json) · [Training code](../../lua/studies/Strategy/45_training.lua) · [Positions and recording](../../lua/studies/Strategy/50_checkpoints.lua)

## Make every control slot count

See the [status and donor analysis](Effects.md) for the distinction between attacks based on enemy HP, damage taken, damage over time, and control. Use the actual donor family to evaluate replacements.

1. **Spread Earthquake before raising it to L5.** At L1 and L5 the listed trigger chance is 12%. Cooldown improves from 7 to 6 s. The measured stun timer gained 2 s on W581 and W1005, including a distant witness at W581, and 1 s on W1000. The raw 0.8 s field alone misses this behavior. Seven L1 sources could supply at most 2 seconds of stun per second on the ordinary target and 1 on the boss before failed rolls, travel or downtime. The second number leaves no margin.
2. **Keep Blind for the gaps.** L5 lists a 16% trigger, 1.3 s duration and 2 s internal cooldown. In W1200 the first Blind arrived at update 349. All four hurts came on updates 273–323. Blind then stayed active through the boss's death, and 386 of 396 recorded miss checks returned true. A check and a hit have different denominators. The boss still began 66 casts.
3. **Use two forms of control.** In forced contacts on W970, Blind suppressed direct damage but left 42 summon hits. In the W1000 stun-only contact, two area hits still landed. Applying both suppressed both kinds of damage in those controls. Permanent coverage against every enemy has not been shown.
4. **Add Timeless when control gaps justify its cost.** At L5 the observed stop lasted roughly 6 s, followed by locks of 2 s globally and 8 s for the caster. Status time paused while overtime continued. With four L1 Earthquake sources, one contact test recorded 24 pulses with 624 gap updates. Adding three Timeless L5 sources produced 18 pulses, 12 during stopped time, with zero gap updates. The benefit came from preserving stun already applied. Even seven Courier partners failed to eliminate downtime in the separate cooldown tests.

### Matched opening test at W581

Eight draw labels per treatment, no initial followers. All four treatments used the **28-Prism** recipe. Remove the listed abilities after promotion and leave the other imprints, gear, positioning and costs fixed. Compare within each label. Observation stopped on a result or update 1,800, about 28.5 battle seconds for survivors.

| Active abilities in the comparison | Still fighting | Lost | Won by cutoff | Roster hurts | Exposed enemy updates |
|---|---:|---:|---:|---:|---:|
| Earthquake and Timeless | 8 | 0 | 0 | 3 | 0 |
| Earthquake only | 8 | 0 | 0 | 8 | 1,428 |
| Timeless only | 0 | 8 | 0 | 76 | 11,342 |
| Neither | 0 | 8 | 0 | 77 | 5,569 |

An exposed update occurs after first control when an enemy has no Blind, stun or time stop. Totals span different fight lengths. Early survival is the endpoint. Earthquake separated all the survivors from the defeats here. Timeless improved coverage when paired with Earthquake. The five-Prism W581 win above came from a separate full fight without Timeless.

The 28-Prism reference used three LV28 Seraphs. One had Overlord, Majesty, Transfer, Execute and Timeless. Two had Blind, Bash, Timeless, Relentless and Earthquake. Five LV15 High Elves all had Blind, with two taking Earthquake and three taking Bash. Every imprint was L5. Its 146 supplied bodies included 138 donors, 18 Prism A, 5 Prism D, 5 Prism W and 20 Legendary W.

[Matched openings](../../output/stage1-27477013/openings-27477013-c4da1e4eb016/guide.md) · [Pulse timings](../../output/stage1-27477013/tactics-27477013-3ea3e38f26fa/pulses.json) · [Boss and clock controls](../../output/stage1-27477013/strategy-27477013-0552ce0167e9/control.json) · [Other rosters](../../output/stage1-27477013/strategy-27477013-0552ce0167e9/teams.json)

## Make enemy scaling work for the team

**Protect last hits.** Overlord occupies one imprint slot. Its observed pool is shared across owners. Levels 1, 2 and 3 allow two, three and four followers. Extra owners did not multiply that cap. A follower killing a victim did not recruit another follower. Execute 5 finished eligible ordinary and Judgement enemies at or below 18% HP, and failed in the gatekeeper control. A retained boss follower expired before the next boss. Plan the boss fight around ordinary recruits.

**Weaken the enemy while keeping its attack.** Majesty 5 cut enemy attack by 42% and max HP by 45%. Overlord took the attack value from before that reduction. The measured non-boss base HP of the follower follows `base enemy HP × (1.018 / 1.036)^max(0, wave − 30)` before follower bonuses. A recruit can therefore keep up with enemy attack much more easily than with enemy HP.

**Group enemies for Transfer.** A forced late-clock contact at 416 s took a 72 attack input to a 43 billion primary hit. Transfer 5 fed 12.9 billion into a second damage calculation. With overtime applied again, the neighbor took 7.74 × 10¹⁸. Distance 36 worked, 37 failed. The fixed-position boss test kept the first detached soul outside this radius. In [moving fights](Scaling.md#moving-targets-and-fresh-followers) one rear Seraph with Soul Split made Transfer useful against a single boss. The lower-cost recipe uses Transfer 4, which spreads 40% to two targets. Level 5 spreads 30% to three. For just one or two neighbors the lower level has the higher per-target fraction. This is a reason to defer the fifth transfer when enemies are sparse.

**Keep measuring paid fighters on ordinary waves.** In the verified Hammer 947 start, no imprint changed from W165 through W1000. The 16,156 subsequent transfers still added 47,489 levels to Seraph. On W901–1000 the median follower share of logged damage over 80 ordinary victories was 34.88%. The W1000 gatekeeper share was 99.9991%. The ordinary-wave hit log covered a median 92.78% of observed enemy maximum HP. These fractions use clipped damage after overtime. The individual fighters' damage meters have a different basis. Neither proves that eliminating training would preserve the ordinary kills and new followers needed to keep up.

The [training analysis](../../autobound/reports/late_training.py) keeps the two kinds of encounter separate. At each hundredth admission it records the current Seraph's level, attack period and HP. It also counts the transfers that actually changed imprints, total level gains and the number of new follower IDs still present at each settlement. Its final window ends at the last complete wave.

**Upgrade before recruiting.** Overlord 4 and 5 add 25% and 50% to new ordinary recruits' attack and HP. In the controlled upgrade series, an older recruit retained 58,660,180,285 attack across both upgrades. Later recruits received the higher multipliers. Promotion traits and other bonuses can still change a particular recruit's stats.

[Recruitment](../../output/stage1-27477013/strategy-27477013-0552ce0167e9/recruitment.json) · [Damage traces](../../output/stage1-27477013/strategy-27477013-0552ce0167e9/damage.json) · [Upgrade controls](../../output/stage1-27477013/upgrades-27477013-85cee52869f1/guide.md)

### When to take D or W

If both surplus donors are in hand, use both. When only one upgrade is feasible before a boss, estimate the fraction **f** of damage that will come from ordinary followers recruited after the upgrade. Hold survival, contact, attack frequency and the rest of the team fixed. Overlord 3 → 4 improves output by `0.25 × f`. Majesty 1 → 2 reduces the enemy HP multiplier from 0.85 to 0.77, equivalent to `0.85 / 0.77 − 1 = 10.39%` more damage. It also cuts enemy attack by another 9.09% relative to Majesty 1.

* For kill speed, favor Overlord 3 → 4 above **41.56%** expected new damage share. For Overlord 4 → 5 versus Majesty 2 → 3 the threshold is **50%**.
* Immediately before a lone boss with an established cohort, Majesty has the immediate effect. Choose Overlord earlier when there is still room to replace most of the damage dealers. If the opening is unsafe, evaluate the defensive benefit separately.
* In the W1000 reference fight the four followers had joined at W991, W996, W998 and W999. The last two supplied 56.30% of raw damage. Even assigning overkill in the least favorable way, the pair accounted for 56.02–56.67% of damage after clipping. The last recruit alone supplied just 20.67–21.32% after clipping. This illustrates how a single wave could change the priority. The actual reference already had both imprints at L5.

### Which items inherit the advantage?

At L2, **Decoy Dummy** started with half the largest allied HP, rounded up for an odd value. This matched 49 recorded starts including 32 matched openings. Fourteen had followers and every one of those used a follower as the maximum. At W1200 the toughest paid fighter had just 318 HP. A follower had 33,100,673,731,590 HP, and the dummy had 16,550,336,865,795. These are entry values. A decoy disappearing during battle or cleanup does not establish how much damage it absorbed.

In a separate W1001 contact the **Guardian Totem** attack query returned 4,209,731,800 with a follower and 72 without. Its trigger requires enemies to reach the totem line. A team that holds enemies far away can waste the slot. This is a fallback to investigate for breaches. The winning rosters did not use it.

### Door choices depend on turnover

For existing followers, prefer lower enemy HP if all else is equal. Where fresh recruits will carry the damage, compare enemy HP divided by enemy attack. On the 64 W1001 host inputs Blood + Sand minimized both measures, at a price of +12% enemy attack and +15% attack speed over the unmodified factors. Check the opening risk first.

For mixed teams, compare `HP / (1 + f × (ATK / minimum offered ATK − 1))` for each door. Here **f** is the fraction of total output that would come from future recruits under the lowest-attack offer. In the separate W990 menu probe, position 3 (Sand + Royal, Gold) minimizes this measure below **46.73%**. Position 1 (Venom + Deep, Core) wins above it. Rewards, enemy attack speed, resistances and survival can override that calculation. These menus were independent probes. The observed W1000 route chose a Gold door leading to Royal + Blood.

[Timing, item and door calculations](../../output/stage1-27477013/priorities-dedef3c36b1c.json) · [All host pairs and door inputs](../../output/stage1-27477013/strategy-27477013-0552ce0167e9/scaling.json)

## How to acquire the rare pieces

Target **1 A pair, 2 D pairs and 1 W pair** if all five Prisms must come from guaranteed X2 awards. They provide 2 A, 4 D and 2 W. The recipe leaves one of each. The spare D and W raised the Seraph to Overlord 4 and Majesty 2 and took it through the LV30 awakening to LV31 in the separate transfer test. The spare A would introduce Timeless and force a slot decision. Keep the five planned slots intact until the coverage problem is clear.

An incidental Prism D is particularly valuable. With one in hand, only one X2 D jackpot is needed for Overlord 3. **Lock it immediately.** That shortcut uses up the D surplus that would have funded Overlord 4.

**Target the exact donor grade.** On an already won X2 line at fresh counters, a golden A line gives a 96% chance of at least one Advanced A, versus 27.75% on a plain line. For Legendary W the advantage can reverse when the Legendary counter is high. On a nine-D X2 jackpot with Rare counter 0 and Legendary counter 75, a golden center raises the modeled chance of a third Prism D from 1.39% to 40.13%. Golden Lever 23 costs a core slot and neither measured plan equipped it. Treat it as a candidate during assembly. The [donor guide](Materials.md) gives the conditions, counters and stone choices.

### The two measured plans

| W41 plan | Equipped core IDs | Charged setup and bet | A pairs | D pairs | W pairs |
|---|---|---|---:|---:|---:|
| Blast, target spin 2 | 04 07 12 15 22 27 41 45 | 100 + 150 + 200 X2 | 140 | 53 | 130 |
| Nudge, target spin 1 | 04 07 12 13 15 19 22 39 | 100 + 200 X2, plus 200 in W40 | 36 | 9 | 43 |

Each of the six cells uses **4,096 attempts**, including all setup failures. The fixtures supplied the cores, prior access to the favorite, a matching donor and 500 W41 gold. Each counted success actually delivered two guaranteed target Prisms. Natural extras and other payouts are excluded. The core choices, spin timing and assists differed between plans. The measured Blast package was ahead for all three targets on both frequency and guaranteed units per 1,000 W41 gold.

1. Select the target with **Old Crown 12** while visible. Retain a matching ordinary donor if there is room. Keep **Bloodline Seal 15** available through the setup spin.
2. Pay for the first spin. Use a matching pair for a symbol Blast or **Hot Chili 41** for a row with at least two ordinary cells and the target as the leftmost non-Joker. Both can activate **Spore Shroom 45** for the target. Use its weight bonus within this wave. A carried Spore flag did not improve the new wave's first spin.
3. On the prepared board, use **Ban Stamp 04** on a visible, ordinary off-target. Make the matching donor the first eligible absorption. Seal supplies three matching cells. Joker absorption failed to supply three Jokers.
4. Arm **X2 07** and leave 350 gold for the second spin and surcharge. **Wildcard 22** gives an additional Joker chance. **Witch's Torch 27** can reroll unprotected cells on the first qualifying win, which can occur during setup. Of 53 D pairs, 28 came directly and 25 through the target spin's Torch follow-up.
5. Count receipts. A Joker can substitute for the target, but nine Jokers alone do not give the desired Prism. Old Crown is the favorite-selection core. The Joker is a distinct wildcard.

**Conditional spending rule to test.** The D mark was active on 1,976 setups. They contained all 53 successes. On those same records, paying 100 on every opening and 350 only after a successful D preparation would have saved 40.3% of W41 gold. For A and W the rule would have discarded 7 and 6 successes. Skipping bets would also change later draws and earnings, so this is a retrospective saving. Zero observed D successes without Spore does not imply impossibility.

### Supply risk

The following calculation treats attempts as independent at the measured W41 rates, repeats each target until its requirement is met, and counts only the guaranteed pairs. The 90th percentile describes a waiting-time model with those fixed probabilities. It omits uncertainty in the rates and all other ways to gain units.

| Plan | Mean attempts | Median | 90th percentile |
|---|---:|---:|---:|
| Blast, four pairs | 215.3 | 193 | 370 |
| Blast, one Prism D already secured | 138.0 | 119 | 253 |
| Nudge, four pairs | 1,119.3 | 981 | 1,998 |
| Nudge, one Prism D already secured | 664.1 | 542 | 1,285 |

These are conditional target attempts. An ordinary run has changing funds, cores, donors, rolls and enemies. The table cannot predict completion wave or survival. Aiming for the exact eight-core hand before building a viable defense also has an acquisition cost.

[Funded attempts](../../output/stage1-27477013/tactics-27477013-3ea3e38f26fa/funding.csv) · [Rates and intervals](../../output/stage1-27477013/tactics-27477013-3ea3e38f26fa/funding.json) · [Upgrade transfers](../../output/stage1-27477013/upgrades-27477013-85cee52869f1/transfers.json) · [Waiting-time calculation](../../output/stage1-27477013/priorities-dedef3c36b1c.json)

## Why the current plan eventually slows down

Holding other factors fixed, late enemy HP grows by 1.036 per wave and attack by 1.018. Even with constant follower replacement, work per unit of attack therefore doubles every **39.55 waves**. The poison multiplier also decays after W150. The overtime damage multiplier is `min(1e9, 1.06^max(0, t − 60))` for late waves, where t is elapsed battle seconds.

At W1200 the Ash + Royal boss began with 3.301 × 10²² HP after Majesty. At 415.657 s the multiplier reached one billion. The boss still had **73.00%** of its HP. It took another 47.07 s to win. Followers supplied over 99.99999% of damage even after clipping overkill. At this point killing speed and opening control are separate constraints.

| Single gatekeeper | Matching new recruits | Keep W1200 attack | New recruits with Overlord 4 and Majesty 2 |
|---|---:|---:|---:|
| W1200 | 462.7 s observed | Same anchor | 445.0 s projected |
| W1300 | 769.2 s | 2,605.5 s | 667.1 s |
| W1400 | 2,537.5 s | 76,216.3 s | 1,948.7 s |
| W1500 | 12,741.3 s | 2,605,034.5 s | 9,343.4 s |

The projections integrate overtime through its ceiling. They assume stationary pre-overtime damage, the same boss and hosts, uninterrupted survival and contact, and four ordinary followers. The projection is separate from the [visible W1300–1450 trial](Speed.md#late-wave-timing). Keep a separate branch for mechanics that scale with **enemy HP** or multiply damage more than once against a lone target. A fixed attack bonus can only delay this bottleneck.

### Test the model on a team earned from W1

The [registered inputs](../../config/gate900.json) fix a timing forecast for W950 and W1000 from the first four-follower W900 path. They contain only gatekeepers at W750, 800, 850 and 900. Label 947, attempt 3, used Hammer and kept Phantom. For each input, integrate the damage multiplier through its observed duration. Multiply by `(1.036 / 1.018) ^ (target − observed wave)`. Take the median adjusted area, then invert the continuous curve. The [estimator](../../autobound/reports/gate_forecast.py) gives 357.06 and 372.10 battle seconds respectively. Do not refit the W1000 forecast after seeing W950.

On W700–900, a retrospective check using the previous four gates each time had a median absolute error of about 1.6 battle seconds. Reaching a gate, winning it, surviving its opening and timing the win are different questions. A failure to win remains a failure and has no observed winning duration. The [campaign report](../../output/stage1-27477013/expeditions/Results.md) records the comparison once the panel has closed.

[Measured ceiling](../../output/stage1-27477013/gatekeeper-27477013-0551450716b7/ceiling.json) · [Forecast and stronger upgrades](../../output/stage1-27477013/outlook-27477013-de8b9ce659d5/forecast.csv)

## Questions from the supplied studies

The initial proposal protected a Normal D during final trimming while retaining a W reserve. The Hammer policy instead uses one reserve for its current target to leave more room for Blind and Earthquake. Check the active [comparison schedule](../Evaluation.md) before interpreting a transfer. Preserve incidental Prism drops separately.

For late bosses, retain per-follower entry stats and the time of the first unblocked attack. Check whether the decoy actually draws it and whether boss damage can scale with HP after the overtime ceiling. Character level by itself is a poor proxy for either outcome.

## Reproduce and update

Run from the AutoBound repository root with Python 3.11+ and PowerShell 7.2+. The archive includes the matched captures. These commands use local files and do not open the game.

```powershell
$set = '.\output\stage1-27477013'
python -B -X utf8 -m autobound outlook $set --verify
python -B -X utf8 -m autobound priorities $set --verify
python -B -X utf8 -m unittest -q tests.strategy.test_balance
```

The tests rebuild each study from its compressed stream and check the combined reports. To replay one study, pass its full directory to `autobound/strategy/stage_strategy.py --replay`. The combined report compares 376 reference values. Changed assumptions suspend projections. Inspect the audit and the raw measurements before changing expected results. An unchanged audit covers only the tested rules.

For a new game build use a fresh output directory. Steam must be running and Slotbound closed. Each selected study uses a separate isolated launch. The loop below runs all five focused studies. To investigate one change, run just its capture with the matching previous folder. See [capture and cleanup notes](../Catalog.md) first.

```powershell
$base = '.\output\stage1-27477013'
$next = Join-Path '.\output' ('stage1-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
foreach ($name in 'strategy', 'openings', 'tactics', 'gatekeeper', 'upgrades') {
    $previous = Get-ChildItem -LiteralPath $base -Directory -Filter "$name-*"
    pwsh -NoProfile -File .\scripts\Capture.ps1 -Study $name -OutDir $next -PreviousStudy $previous.FullName
    if ($LASTEXITCODE) { throw "Capture failed for $name" }
}
python -B -X utf8 -m autobound outlook $next
if ($LASTEXITCODE) { throw 'Review the five captures' }
python -B -X utf8 -m autobound priorities $next
```

Keep one study of each type in a set. Catalog, collector, game binary and analyzer fingerprints must match. Each new capture retains its own catalog. The [optional materials study](Materials.md#check-another-board-offline) has its own replay and update procedure. Older broad mechanics queries in [Mechanics.md](../mechanics/README.md) require their original full mechanics stream. The five focused studies are self-contained and cannot substitute for that stream.
