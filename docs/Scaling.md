# Stage 1 damage scaling

Slotbound 1.0.5 · build 27477013. This study uses detached battles. The [continuous run](Speed.md#continuous-run) measures the actual Watch policy.

## Decision

Keep the current player formation. **No sustained percentage hit on a single late gatekeeper stood out.** The game produced a large return hit with two nearby enemies. It did not appear on a lone gatekeeper or at long range. This does not justify dropping a control imprint or a follower from the current team.

**Across all 120 Prism comparisons**, multiplying current and maximum enemy HP by 100 kept the measured attack inputs identical and left the enemy's absolute HP loss unchanged. Across 356 class comparisons, 354 matched hit timing, actor and flags, and all 354 had identical amounts. Two others had equal totals but a different event sequence. Two Joker pairs differed in HP loss by less than 0.000002 due to the precision of the recorded numbers. These comparisons include unawakened units and legal hands with every Prism choice, including both exclusive choices for each final class. Only 51 of the 141 equipped Prism class and effect pairs had a parameter lookup in both matched arms. Conditional effects can remain idle.

### What the follow-ups actually do

| Mechanism | Observation | Implication |
|---|---|---|
| Chain, Volley and Transfer | With 1,000 ATK at 416 seconds, a second enemy 24 units away allowed a return hit of 4.32 × 10¹⁹ on the first. In 560 updates it lost 2.592% of a supplied 10²² HP. At distance 96 or against the solo gate, the first target lost about 1.092 × 10¹³ HP, equal to Volley alone on the gate. | A large hit in a crowd. The percentage is specific to this HP input. The [unfinished W1271](Speed.md#continuous-run) pair stayed well apart. |
| Soul Split | The detached soul appeared. The Overlord recruit produced identical HP loss with and without the mark in all four paired windows, including W1400 and W1600. Chain could strike the soul, but the lone boss saw no second overtime amplification. | No solution to the single-target slowdown in these windows. |
| J04 Support Card III | Next to a paid archer, six indirect shots at the cap used 60 billion per shot after a 600 billion hit. Each removed about 60 billion. No such requests appeared alongside the recruited unit. | No second application of overtime. |
| W09 Counterblow and J06 Return to Sender III | At W1400 the supplied 10³⁰ HP actors returned up to 6.025 × 10²⁰ and 9.414 × 10²⁰. The same 100,000 HP actors produced zero indirect returns in all five late-wave cases for each effect. | The effects require qualifying hits and did not rescue a unit facing lethal damage. |
| Counter Stance | With 100,000 HP, forced readiness and the clock at its cap, the W1000 target lost 6.483% during the window. W1400 lost 0.00648% and W1600 lost 0.000179%. | The returned attack falls behind HP. |
| Execute 5 | The ordinary target died on a hit from 17% and survived from 19%. On W1000 the gatekeeper lost the same 2,400 HP with or without the mark at either starting fraction. | Useful for ordinary last hits. |
| Self Destruct 5 | At W1 the explosion was 1,000 when the target had either 10⁸ or 10¹⁰ HP. Raising the **owner's** maximum HP tenfold also raised the blast tenfold. | The explosion tracks its owner. |
| Majesty 5 | The [earlier paired tests](Mechanics.md#paired-imprints-and-revival-timing) show a strongest-only reduction to 55% HP. Changes to the strongest owner preserve the current fraction. | Keep the existing reduction. Additional holders cannot repeatedly remove 45%. |

The archer and warrior are the paid partners in the Support Card controls. The other partner was recruited on the previous wave. The cards and reflections are measured using indirect damage inputs and isolated HP deltas, since some of these bypass the ordinary hit callback. Tests that requested a different enemy ATK in the return fixture did not reliably change incoming damage. Use the recorded inputs and native wave comparisons instead.

### Poison and the HP display

The [periodic measurements](../output/stage1-27477013/experiments/scaling-27477013-6f927b1e35ae/periodic_damage.csv) separate single-input updates from simultaneous attacks. Poison 5 produced the expected 2% at W1. After W150 its raw fraction is multiplied by `1.036^(150 − wave)`. Actual HP loss can round to zero.

| Gatekeeper at 416 s | Poison input | Spacing below starting HP | Median HP loss | Isolated pulses with zero loss |
|---|---:|---:|---:|---:|
| W1000 | 48,788 | 4,096 | 49,152 | 0 / 9 |
| W1050 | 52,614 | 32,768 | 65,536 | 0 / 9 |
| W1100 | 50,223 | 131,072 | 0 | 11 / 11 |
| W1400 | 44,005 | 4,294,967,296 | 0 | 13 / 13 |
| W1600 | 50,701 | 8,796,093,022,208 | 0 | 11 / 11 |

This describes the sampled health ranges. A different remaining HP, modifier or target can change rounding. W1100 is the first sampled zero in this series.

## The late-wave constraint

A constant bonus can help a run survive without closing the growth gap. For otherwise identical enemies, the ratio of HP to fresh follower ATK grows by `1.036 / 1.018` each wave. Once overtime reaches its ceiling of 1 billion at about 415.65 battle seconds, the work left per swing doubles every 39.55 waves. A 10% bonus offsets about 5.4 waves, a doubling offsets 39.55 and 5.77× offsets about 100. Enemy type, host, follower age, movement, uptime and damage reduction also matter. This calculation measures relative work. It cannot predict an exact clear time.

A new route would need a repeatable source that tracks current or maximum enemy HP, a way to compound damage, or a way to avoid a long single-target fight under the normal victory rules. Measure the target's HP after a hit. A positive damage callback alone can leave a very large health bar unchanged.

## Acquisition and coverage

* The [source index](../output/stage1-27477013/research/damage_sources.csv) covers 125 skills, 33 imprint definitions, 177 awakenings, 32 traits and 10 factions. Its dependency labels are hypotheses derived from the rules. An ID is meaningful within its category. W09 is both the class Phantom and the awakening Counterblow.
* The [Prism table](../output/stage1-27477013/research/prism_classes.csv) lists all 12 final classes, their primary skills, family signatures and legal choices. All 141 Prism owner and awakening pairs cover 91 different effects. The 62 final classes together have 699 eligible pairs.
* The game offered and accepted a first pick for every pair. Two further legal choices advanced the first pick to II and III. The [stage table](../output/stage1-27477013/experiments/scaling-27477013-6f927b1e35ae/awakening_stages.csv) combines 2,097 observations into 531 effect-stage rows after comparing owners. Named parameters remain separate when a skill has multiple arrays. Admission checks cover 38 level and stage combinations. Rank three reaches awakenings at levels 30, 60 and 100. The two higher data entries require ranks four and five. Imprints can reach L5 independently.
* Family signatures cover 31 direct donor paths. Fortify and Amplify have definitions but no direct donor in the measured roster. [Promotion and transfer](Mechanics.md#awakening) keep class skills distinct from imprints.

## How the comparison works

[Class contrasts](../output/stage1-27477013/experiments/scaling-27477013-6f927b1e35ae/contrasts.csv) · [Individual contacts](../output/stage1-27477013/experiments/scaling-27477013-6f927b1e35ae/contacts.csv) · [Study summary](../output/stage1-27477013/experiments/scaling-27477013-6f927b1e35ae/scaling.json)

The primary contrast multiplies both current and maximum target HP by 100 while keeping the target at 60% health. Both contacts start with the same public draw label. A separate arm doubles the owner's ATK. Prism hands also get two extra arms, one changing only maximum HP and the other changing only current HP. This distinguishes a percentage of the target's HP from a fixed bonus that turns on at low HP.

| Class test | Hands or forms | Targets and inputs | Contacts |
|---|---:|---|---:|
| Final Prism | 12 unawakened and 48 stage III hands | W1 and W1000, five inputs | 600 |
| Other final classes | 55 stage III hands across 49 classes | W1 and W1000, three inputs | 330 |
| Earlier forms | 62 rank-two forms and rank-one Joker | W1 and W1000, three inputs | 378 |

Of 1,708 recorded cases, 1,701 qualified. Six Heavy Cavalry contacts lacked Crushing Slam on the deployed actor. A separate late explosion control supplied the wrong HP and clock arguments. The collector now passes the intended inputs. The archive retains and excludes all seven records. The remaining class hands list 124 of the 125 indexed skills and all 177 awakening IDs. The index still covers Heavy Cavalry.

One class contact lasts 540 updates at 1/60 s each. The study places a partner nearby, readies skills, and holds the enemy stunned and blind to isolate outgoing damage. The attack comparison excludes the partner's direct attacks and retains other sources such as summons. It requires matching actor, tick and flags before interpreting an amount change. The HP delta includes all sources. Personal damage, damage after defense, damage callbacks and observable HP changes are separate columns.

Equipping a hand establishes availability. Reading a parameter establishes a lookup. Neither confirms activation of every conditional effect. A single-target test may miss effects that require kills, incoming attacks, additional enemies, movement or revival. Combinations cover choices in a bounded number of hands. They do not exhaust every possible triple or update order. See the [earlier activation probes](Mechanics.md#from-setup-to-a-measured-response) for different trigger conditions.

## Reproduce

Close Slotbound before a fresh capture. The capture uses the game's ordinary combat callbacks on detached battlefields, with supplied positions, clocks, cooldowns and HP where indicated. These exercises have no campaign credit. Run the following from the repository root with the [development prerequisites](Architecture.md).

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
