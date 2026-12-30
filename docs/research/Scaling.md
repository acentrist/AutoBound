# Stage 1 damage scaling

Slotbound 1.0.5 · build 27477013. This study uses detached battles. The [continuous run](Speed.md#continuous-run) measures the actual Watch policy.

## Decision

**Keep the recruiting Seraph and add Soul Split to one trained support.** No sustained percentage hit on a single late gatekeeper stood out. A moving boss can come within Transfer range of its detached soul. That interaction substantially improved damage in some encounters. [Moving targets and fresh followers](#moving-targets-and-fresh-followers) explains why the fixed-position experiment missed it.

**Across all 120 Prism comparisons**, multiplying current and maximum enemy HP by 100 kept the measured attack inputs identical and left the enemy's absolute HP loss unchanged. Across 356 class comparisons, 354 matched hit timing, actor and flags, and all 354 had identical amounts. Two others had equal totals but a different event sequence. Two Joker pairs differed in HP loss by less than 0.000002 due to the precision of the recorded numbers. These comparisons include unawakened units and legal hands with every Prism choice, including both exclusive choices for each final class. Only 51 of the 141 equipped Prism class and effect pairs had a parameter lookup in both matched arms. Conditional effects can remain idle.

### What the follow-ups actually do

| Mechanism | Observation | Implication |
|---|---|---|
| Chain, Volley and Transfer | With 1,000 ATK at 416 seconds, a second enemy 24 units away allowed a return hit of 4.32 × 10¹⁹ on the first. In 560 updates it lost 2.592% of a supplied 10²² HP. At distance 96 or against the solo gate, the first target lost about 1.092 × 10¹³ HP, equal to Volley alone on the gate. | A large hit in a crowd. The percentage is specific to this HP input. The [unfinished W1271](Speed.md#continuous-run) pair stayed well apart. |
| Soul Split | The [stationary test](../../lua/studies/Scaling/70_souls.lua) held the boss at x = 455. The first detached soul appeared at x = 501. Recruits produced identical HP loss in four paired windows, including W1400 and W1600. | The horizontal gap of 46 already exceeded the measured Transfer radius of 36. This comparison cannot rule out closer encounters. |
| J04 Support Card III | Next to a paid archer, six indirect shots at the cap used 60 billion per shot after a 600 billion hit. Each removed about 60 billion. No such requests appeared alongside the recruited unit. | No second application of overtime. |
| W09 Counterblow and J06 Return to Sender III | At W1400 the supplied 10³⁰ HP actors returned up to 6.025 × 10²⁰ and 9.414 × 10²⁰. The same 100,000 HP actors produced zero indirect returns in all five late-wave cases for each effect. | The effects require qualifying hits and did not rescue a unit facing lethal damage. |
| Counter Stance | With 100,000 HP, forced readiness and the clock at its cap, the W1000 target lost 6.483% during the window. W1400 lost 0.00648% and W1600 lost 0.000179%. | The returned attack falls behind HP. |
| Execute 5 | The ordinary target died on a hit from 17% and survived from 19%. On W1000 the gatekeeper lost the same 2,400 HP with or without the mark at either starting fraction. | Useful for ordinary last hits. |
| Self Destruct 5 | At W1 the explosion was 1,000 when the target had either 10⁸ or 10¹⁰ HP. Raising the **owner's** maximum HP tenfold also raised the blast tenfold. | The explosion tracks its owner. |
| Majesty 5 | The [earlier paired tests](../mechanics/Combat.md#paired-imprints-and-revival-timing) show a strongest-only reduction to 55% HP. Changes to the strongest owner preserve the current fraction. | Keep the existing reduction. Additional holders cannot repeatedly remove 45%. |

The archer and warrior are the paid partners in the Support Card controls. The other partner was recruited on the previous wave. The cards and reflections are measured using indirect damage inputs and isolated HP deltas, since some of these bypass the ordinary hit callback. Tests that requested a different enemy ATK in the return fixture did not reliably change incoming damage. Use the recorded inputs and native wave comparisons instead.

## Moving targets and fresh followers

The [W1503 Deep Cave post](https://www.reddit.com/r/slotbound/comments/1yoqi8b/not_1_but_ill_settle_for_3_using_tech_i/) suggested checking Shadow Clone, crowd control and Soul Split together. The [Endless guide](https://slotbound.net/endless) and [imprint guide](https://slotbound.net/imprints) supplied other leads. The comparisons below use the installed game. They do not recreate the poster's full roster or manual interventions.

[26 detached battles](../../output/stage1-27477013/expeditions/soul_split.csv) used map 1677408962, draw label 9551, eight paid fighters and the [eight items](../policy/Equipment.md#fixed-eight). The W1372 input came from W1350 and the later inputs from W1400. The main Seraph at W1400 was LV85,738. The setup supplied trained marks, Eclipse and Frankenstein. Combat used the game's movement, cooldowns and damage. Cutoffs record the last observation. Only a game result counts as a win or loss.

| Wave | Followers at entry | Control | One split | Two splits |
|---|---|---|---|---|
| W1372 | Four | Won in 532 s | Won in 477 s | Won in 476 s |
| W1372 | Zero | 54.3% left | 42.8% left | 23.2% left |
| W1400 | Four | Won in 1,059 s | Won in 865 s | Won in 817 s |
| W1400 | Zero | Under 0.000001% removed | 26.40% removed | Lost after 945 s |

Times are battle seconds. Every win in this table preserved 7 base HP. The zero-entry observations end near 1,150 s unless the base falls first. W1372 measures remaining aggregate enemy HP relative to its observed peak. W1400 measures boss HP directly. The W1372 wins took 5.20, 5.40 and 5.28 wall seconds. A shorter battle can still take longer to compute.

* **One rear Seraph.** Replace Volley with Soul Split 5 on support 3. At W1400 without followers the soul was within range in 628 of 1,274 updates with both targets alive. Removing Transfer from everyone reduced the loss to under 0.000001%. Giving the mark to Eclipse instead barely moved the bar in its window. A second holder on support 5 improved one win but lost one test with no recruits. Keep one for now. The casts, gaps and update sizes can vary.
* **Clones and Bloodbath.** In trial 103 the lead had Bloodbath +8% and the fourth Orc Veteran already had +4%. Giving the four remaining Volley archers Shadow Clone grew the number of distinct allied bodies seen from 13 to 345. The peak boss hit from the fourth recruit in each shared 100-second window from 420 through 799 stayed identical. Clone expiry offered no evidence of cumulative attack growth. In a separate drop check, the same donor opened the imprint panel on a paid Seraph but produced no panel on an Orc Veteran.
* **W1600.** With four recruits obtained from a weakened W1599 setup, the control, one split and one split with Ruin + Chain removed **1.86%, 1.98% and 1.84%** of boss HP by approximately 825 s. With no recruits, one split removed **0.01355%**. The W1599 recruits rolled different traits. The small differences between four-recruit teams cannot establish a winner. Keeping four effective attackers mattered far more than the tested mark swaps.

### Phantom against Grimwolf Orc at W1540

In [two paired windows](../../output/stage1-27477013/expeditions/phantom_chain.csv), replacing Phantom's spare Majesty 5 with Chain 5 roughly doubled its own recorded hit damage. The effect on boss HP and the number of summons varied. The lead Seraph kept Majesty 5, Execute and Overlord.

| Four followers from | Phantom mark | Phantom raw damage | Boss HP removed | Enemies left | Wall seconds |
|---|---|---:|---:|---:|---:|
| W1400 fixture | Majesty | 4.81 × 10²³ | 0.135% | 25 | 16.77 |
| W1400 fixture | Chain | 1.09 × 10²⁴ | 0.227% | 35 | 26.04 |
| W1539 setup | Majesty | 4.24 × 10²³ | 2.249% | 31 | 15.75 |
| W1539 setup | Chain | 8.68 × 10²³ | 2.114% | 27 | 16.44 |

Each window ends just after 510 battle seconds. The W1400 fixture supplied the paid team with two Engineers, one Soul Split and a fully trained Phantom hand. Map 1677408962, draw label 9551 and Frost/Blood were fixed. For the second pair, the lead took last hits in a weakened W1539 setup. Both W1540 arms used copies of the same four recruits, including their traits. No follower died. Movement and spawns could diverge. The two pairs used different follower types as well as different recruitment waves.

Raw damage sums Phantom's hit events against enemies other than detached souls. It can include overkill. Boss HP loss measures the entire team. These are detached observations that exclude rendering. Neither pair establishes a faster clear or an end to the buildup of summons.

### Stopping Grimwolf summons

The W1570 defeat ended with 16 allied deaths. The last observation showed zero followers and 195 enemies. On this map W1570 is a sudden-death Grimwolf Orc fight. A separate one-fighter test ended at 0 base HP after that fighter died, with no breach. The original record lacks the order of deaths and the boss's own HP.

In a 43.7-second close-contact check, Grimwolf summoned 16 wolves with no control and 16 with continuous Blind. Continuous stun and time stop each yielded zero wolves. The boss skill callback still ran under stun, so we counted the wolves that actually appeared. Bash 5 has an 18% chance on attack to stun for 1.3 seconds, with a two-second internal cooldown.

The [detached battles](../../output/stage1-27477013/expeditions/grimwolf_bash.csv) used a supplied two-Engineer roster with Chain, one Soul Split and Earthquake on the lead. [Bash replaces Volley](../policy/Lineup.md#bash-on-the-control-seraphs) on the other three support Seraphs. These W1570 windows show wolf counts.

| Draw label | Battle seconds | Volley | Three Bash |
|---|---:|---:|---:|
| 9551 | 450 | 10 | 0 |
| 9557 | 535 | 18 | 0 |
| 9573 | 450 | 16 | 0 |

On 9557, using smaller updates near stun expiry still allowed 18 wolves. Replacing two Volleys with Timeless allowed four. Two Bash holders also prevented summons in both 450-second windows. Three give the full formation an additional source of stun if one archer falls.

**Completed battles.** Three Bash holders cleared W1540 in 5,535 battle seconds and two standalone W1570 fights in 6,790 and 6,992. A separate test used the live intake policy with 15 supplied Advanced W donors. Three replacements and 12 upgrades produced Bash 5 on all three supports. W1569 cleared in 9,971 seconds. The same team went straight into W1570 and won in 8,285 seconds.

**Two-slot Phantom.** With Demolitionist in place of Frankenstein, the two remaining control Seraphs allowed 26 wolves in a 450-second window with Volley. After ten Advanced W absorptions, both had Bash 5 and the team cleared W1570 in 7,053 seconds. All five completed Grimwolf battles with Bash ended with zero wolves, zero allied deaths, four active followers and 7 base HP.

**Tradeoffs.** Both lineups cleared W1337 and W1565. The Bash team took 12 fewer battle seconds at W1337 and 233 more at W1565. A separate W1569 test with supplied marks reached the wall-time cutoff with one enemy left. These few battles cannot establish an average speedup or a win rate.

At W1600, Volley and Bash removed 2.39% and 2.43% of Orc Arch Shaman's HP in 825 battle seconds. That pair used copies of the same four recruits after an earlier setup supplied none to one team. At W1630, Grimwolf summoned 16 wolves with Volley and none with Bash in 450 seconds. Both tests ended at the observation limit.

The harness recruited four followers from a weakened preceding wave, kept the measured enemies at their native stats and ran the accelerated combat schedule without rendering. The sequence recruited before W1569 only. Equal draw labels can still produce different follower traits. Wall seconds exclude setup and rendering. The CSV marks unfinished observations as `window` or `wall`. Boss free time counts seconds after the first ten without stun or time stop, including time under Blind.

### Transfer on rear archers

In [paired W1001 tests](../../output/stage1-27477013/expeditions/transfer_control.csv), one Seraph attacked a fixed target with three ordinary enemies in Transfer range. With only Blind 5 and Bash 5 alongside Transfer, each level produced 1,328 direct hits across 18 trials. Raising Transfer from 4 to 5 increased Blind and stun applications on neighbors from 305 to 369. The primary target saw 210 and 196 respectively. Without Transfer or with all neighbors out of range, no neighboring enemy received either effect.

With Earthquake 5, Relentless 5, Scatter Scope 2 and Archer Manual 3 added, the total time enemies spent blinded or stunned rose from 803.6 to 864.1 enemy-seconds across 12 pairs. Count overlapping effects once per enemy. Time on the primary target alone fell from 259.6 to 249.0 seconds. The [rear archers](../policy/Lineup.md#after-recruitment) favor wider coverage. These trials do not establish a higher boss win rate.

### Reading the trial labels

Trial 99 counted souls in the clock's threat check. Later trials exclude them. The soul columns count updates, not seconds. The first test substituted an Eclipse with the visible LV12,345 hand of Shadow Clone 5, Execute 2, Transfer 5, Earthquake 5 and Relentless 5. Losing Majesty changed the initial HP. Compare that hand only within its own group.

* `split` swaps one Volley for Soul Split. `archer` moves that change to Eclipse. `pair` adds a second holder. `nospread` removes all Transfer marks.
* `clone` replaces remaining support Volleys with Shadow Clone. `push double` replaces Transfer on two supports with Knockback and Soul Split. `blood` supplies the lead trait.
* `ruin chain` and `mainclone chain` replace Execute and Relentless on the lead. These tests give up the ordinary-wave finisher. Boss-only performance would need to justify that cost.
* The W1599 setup supplied last hits to the leader. The W1600 clock, enemy HP and damage were unmodified by the setup. A common draw label does not guarantee matching recruits, timing or movement.

### Poison and the HP display

The [periodic measurements](../../output/stage1-27477013/experiments/scaling-27477013-6f927b1e35ae/periodic_damage.csv) separate single-input updates from simultaneous attacks. Poison 5 produced the expected 2% at W1. After W150 its raw fraction is multiplied by `1.036^(150 − wave)`. Actual HP loss can round to zero.

| Gatekeeper at 416 s | Poison input | Spacing below starting HP | Median HP loss | Isolated pulses with zero loss |
|---|---:|---:|---:|---:|
| W1000 | 48,788 | 4,096 | 49,152 | 0 / 9 |
| W1050 | 52,614 | 32,768 | 65,536 | 0 / 9 |
| W1100 | 50,223 | 131,072 | 0 | 11 / 11 |
| W1400 | 44,005 | 4,294,967,296 | 0 | 13 / 13 |
| W1600 | 50,701 | 8,796,093,022,208 | 0 | 11 / 11 |

This describes the sampled health ranges. A different remaining HP, modifier or target can change rounding. W1100 is the first sampled zero in this series.

## Growth traits

[Eight detached boss tests](../../output/stage1-27477013/expeditions/growth_traits.csv) started with eight paid fighters, one Soul Split and zero followers. For Calculated Luck, the harness sent one new winning line per event to the native Nudge handler. For Combat Experience, it set the lead's kill count. The counters are favorable inputs. No run earned them during this test.

| Lead or formation | W1400 outcome | W1600 boss HP removed by about 825 battle seconds |
|---|---|---|
| No growth trait | Lost at 166.47 s | Lost at 166.47 s |
| Calculated Luck | 1,200 events, +600% ATK. Won in 770.39 s, HP 7 | 1,600 events, +800% ATK. Removed 0.12811% |
| Combat Experience | 3,600 kills, +360% basic damage. Won in 967.46 s, HP 7 | 3,700 kills, +370% basic damage. Removed 0.06180% |
| Equal levels on six Prism archers | — | LV14,320 each. Removed 0.01884% |
| Crescent Queen replacing Phantom | — | Under 0.000001%. No soul within 36 units |

All surviving W1600 cases ended at the observation limit. The equal-level test rebuilt promotions and used Range Pressure, Long Reach and Focus Fire on all six archers, changing awakening history as well. In an earlier trial the no-growth team survived the window and removed 0.01355%. Movement and early deaths can change the result. Four fresh followers removed 1.84–1.98% in the earlier windows.

Both [traits](../../output/build-27477013-a7026c71322c/traits.json) come from the single spawn roll. A separate 4,096-draw sample using the game's Prism A spawn context with all unlocks produced 127 Calculated Luck and 359 Combat Experience options. Calculated Luck requires its unlock. Combat Experience requires a basic attack. The [player](../policy/Lineup.md#after-recruitment) uses these as tie-breakers. It keeps investing in a trained lead and preserves recruitment.

## Beyond W1600

The [W1620–1622 record](../../output/stage1-27477013/expeditions/late_route_1620.csv) follows a single battlefield across three consecutive fights. Start with the W1400 formation above, including one Soul Split holder. Weaken the W1619 enemies and supply last hits to acquire four ordinary recruits, then use normal enemy HP, movement, damage, combat clocks and victory conditions from W1620 onward. Use label 217 for setup and 9551 at each measured admission. Restore the supplied paid positions on admission. The harness takes rewards and favors Gold at the door. It does no shopping, spinning or training between these fights. This fixture predates the final role priorities. Awakening rolls and Phantom’s unfinished imprints differ from the [target formation](../policy/Lineup.md#after-recruitment). This tests late combat in isolation. It does not establish a W1 run or a leaderboard result.

| Wave | Hosts | Battle seconds | Wall seconds | Base HP | Roster followers at settlement |
|---|---|---:|---:|---:|---:|
| W1620 | sand / shadow | 29,162.08 | 229.28 | 7 | 4 |
| W1621 | venom / sand | 52,560.75 | 404.19 | 7 | 4 |
| W1622 | venom / sand | 14,163.62 | 120.53 | 7 | 4 |

The boss at W1620 took 29,162 battle seconds. The clipped damage credited to followers was equivalent to 94.5% of its starting HP. Some damage paths bypass that callback. This measures the scale of follower damage. Some HP loss cannot be attributed.

W1621 took longer. The first nonempty sample showed three active followers. At update 60,060 of 60,065 a new Orc Berserker appeared on the roster. Four followers entered W1622. The recorded ratios use the sum of current HP over the sum of maximum HP for **living bodies**. Killing a low-health enemy can raise this ratio. A jump from 10.1% with two enemies to 37.8% with one does not establish healing. Sample counts are active followers in combat. Settlement counts are roster entries.

A recruit of the same type from 40 waves earlier has about 49% of the fresh recruit's base attack under the measured growth rule. Preserve the real last-hit route through Overlord and Execute. More Overlord owners still [share the same four places](Strategy.md). The [older continuous run](../../output/stage1-27477013/expeditions/continuous_run.csv) entered every fight from W1100 through W1270 with four followers, then lost them in W1271. The main uncertainty is how often the team can keep or replenish them.

## The late-wave constraint

A constant bonus can help a run survive without closing the growth gap. For otherwise identical enemies, the ratio of HP to fresh follower ATK grows by `1.036 / 1.018` each wave. Once overtime reaches its ceiling of 1 billion at about 415.65 battle seconds, the work left per swing doubles every 39.55 waves. A 10% bonus offsets about 5.4 waves, a doubling offsets 39.55 and 5.77× offsets about 100. Enemy type, host, follower age, movement, uptime and damage reduction also matter. This calculation measures relative work. It cannot predict an exact clear time.

A new route would need a repeatable source that tracks current or maximum enemy HP, a way to compound damage, or a way to avoid a long single-target fight under the normal victory rules. Measure the target's HP after a hit. A positive damage callback alone can leave a very large health bar unchanged.

## Acquisition and coverage

* The [source index](../../output/stage1-27477013/research/damage_sources.csv) covers 125 skills, 33 imprint definitions, 177 awakenings, 32 traits and 10 factions. Its dependency labels are hypotheses derived from the rules. An ID is meaningful within its category. W09 is both the class Phantom and the awakening Counterblow.
* The [Prism table](../../output/stage1-27477013/research/prism_classes.csv) lists all 12 final classes, their primary skills, family signatures and legal choices. All 141 Prism owner and awakening pairs cover 91 different effects. The 62 final classes together have 699 eligible pairs.
* The game offered and accepted a first pick for every pair. Two further legal choices advanced the first pick to II and III. The [stage table](../../output/stage1-27477013/experiments/scaling-27477013-6f927b1e35ae/awakening_stages.csv) combines 2,097 observations into 531 effect-stage rows after comparing owners. Named parameters remain separate when a skill has multiple arrays. Admission checks cover 38 level and stage combinations. Rank three reaches awakenings at levels 30, 60 and 100. The two higher data entries require ranks four and five. Imprints can reach L5 independently.
* Family signatures cover 31 direct donor paths. Fortify and Amplify have definitions but no direct donor in the measured roster. [Promotion and transfer](../mechanics/Training.md#awakening) keep class skills distinct from imprints.

## How the comparison works

[Class contrasts](../../output/stage1-27477013/experiments/scaling-27477013-6f927b1e35ae/contrasts.csv) · [Individual contacts](../../output/stage1-27477013/experiments/scaling-27477013-6f927b1e35ae/contacts.csv) · [Study summary](../../output/stage1-27477013/experiments/scaling-27477013-6f927b1e35ae/scaling.json)

The primary contrast multiplies both current and maximum target HP by 100 while keeping the target at 60% health. Both contacts start with the same public draw label. A separate arm doubles the owner's ATK. Prism hands also get two extra arms, one changing only maximum HP and the other changing only current HP. This distinguishes a percentage of the target's HP from a fixed bonus that turns on at low HP.

| Class test | Hands or forms | Targets and inputs | Contacts |
|---|---:|---|---:|
| Final Prism | 12 unawakened and 48 stage III hands | W1 and W1000, five inputs | 600 |
| Other final classes | 55 stage III hands across 49 classes | W1 and W1000, three inputs | 330 |
| Earlier forms | 62 rank-two forms and rank-one Joker | W1 and W1000, three inputs | 378 |

Of 1,708 recorded cases, 1,701 qualified. Six Heavy Cavalry contacts lacked Crushing Slam on the deployed actor. A separate late explosion control supplied the wrong HP and clock arguments. The collector now passes the intended inputs. The archive retains and excludes all seven records. The remaining class hands list 124 of the 125 indexed skills and all 177 awakening IDs. The index still covers Heavy Cavalry.

One class contact lasts 540 updates at 1/60 s each. The study places a partner nearby, readies skills, and holds the enemy stunned and blind to isolate outgoing damage. The attack comparison excludes the partner's direct attacks and retains other sources such as summons. It requires matching actor, tick and flags before interpreting an amount change. The HP delta includes all sources. Personal damage, damage after defense, damage callbacks and observable HP changes are separate columns.

Equipping a hand establishes availability. Reading a parameter establishes a lookup. Neither confirms activation of every conditional effect. A single-target test may miss effects that require kills, incoming attacks, additional enemies, movement or revival. Combinations cover choices in a bounded number of hands. They do not exhaust every possible triple or update order. See the [earlier activation probes](../mechanics/Training.md#from-setup-to-a-measured-response) for different trigger conditions.

## Reproduce

Close Slotbound before a fresh capture. The capture uses the game's ordinary combat callbacks on detached battlefields, with supplied positions, clocks, cooldowns and HP where indicated. These exercises have no campaign credit. Run the following from the repository root with the [development prerequisites](../Architecture.md).

```powershell
python -B -X utf8 -m autobound scaling-index
$dst = Join-Path $env:TEMP ("autobound-scaling-" + [guid]::NewGuid().ToString("N"))
.\scripts\Capture.ps1 -Study scaling -OutDir $dst
python -B -X utf8 -m autobound scaling $dst --archive
```

For an offline check of the archived inputs and derived tables, run

```powershell
python -B -X utf8 -m autobound scaling output/stage1-27477013/experiments/scaling-27477013-6f927b1e35ae --replay
```
