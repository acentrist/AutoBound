# Stage 1 enemy effects and spare imprints

The [effect index](../../output/stage1-27477013/expeditions/status_catalog.csv) links all 33 imprint definitions and 125 skills to the [155 observed forms](../../output/stage1-27477013/roster/forms.csv). A row marked **outside screen** describes an ability outside the selected enemy effects. It remains available in the catalog for review. The index includes the level-five imprint or skill description and numeric parameters. The [full skill records](../../output/build-27477013-a7026c71322c/skills.json) retain additional runtime fields.

The [support table](../../output/stage1-27477013/expeditions/status_support.csv) covers 177 awakenings and 42 Stage 1 items. It lists eligible classes and the text at the first and last defined levels. Read IDs together with their type. For example, awakening A04 is Focus Fire, while unit A04 is Deadeye. A level in the text does not guarantee the owner can attain it. The owner, capacity and choices determine the actual bonus. Rapid Bleeding and Spreading Fire modify existing damage. Blazing Blade scales on the owner's ATK. Return to Sender and Counterblow require incoming hits and depend on the attack, whose growth trails enemy HP.

All 42 Stage 1 items have one more localized effect text than ordinary purchase levels. The table caps the displayed item effect at the installed `maxLevel`, checks its price list and records extra text levels separately. For example, the tested Burning Heart at level one gives +50% basic damage. An English description for level two exists but the ordinary price list ends at one.

## What can keep up with HP growth?

See the [late damage study](Scaling.md) for the Prism comparisons, Poison rounding, return hits and the single-target limit.

**Keep the control line and recruit fresh followers.** The successful Stage 1 path kept Poison 3 on Phantom. At W1000 the [estimated pulse](../../output/stage1-27477013/expeditions/poison_pulses.csv) was 23,571 against 1.675 × 10¹⁹ HP. Even L5 would yield about 29,464 before other modifiers. The Orc Veterans dealt more than 99.999% of entry HP. Effects that increase their damage or let them keep attacking can be valuable. No tested recurring ailment kept a constant fraction of enemy HP at late waves.

| Mechanism | Where to get it | What it can do | Limitation |
|---|---|---|---|
| Majesty | Prism W imprint | At L5 the observed HP and ATK factors were 0.55 and 0.58. | Reduces the initial burden once. A second holder does not imply a second multiplication. |
| Execute | Rare D imprint | L5 removes the last 18% when a qualified hit lands. This helps the Overlord owner win the kill. | Failed against the gatekeeper. |
| Poison | Advanced M imprint | Nominally 2% at L5 every half second. | One shared stack. After W150 the game reduces the fraction by the inverse of enemy HP growth. |
| Ruin | Prism H imprint | Repeated damage based on its owner's ATK. | Personal attack progression cannot track the HP exponent. |
| Overlord | Prism D imprint | Acquires enemy ATK before Majesty. Fresh ordinary recruits get a 1.5 factor at L5. | The growth factor of 1.018 still trails HP growth of 1.036. |
| Transfer | Normal M imprint | Uses damage already dealt and can receive the overtime multiplier twice. | Needs a neighbor within 36 units. A [detached soul](Scaling.md#moving-targets-and-fresh-followers) can provide one even against a single moving boss. |
| Deadly Bullet | Deadeye, branch of Advanced A | At W1000 a marked foe took 15% more from follower basics. | Class skill. The donor imprint is Blind. Damage depends on mark uptime. |
| Blind, Earthquake, Timeless | Advanced A, Legendary W, Prism A | Limit enemy action even as attack rises. | Early hits, boss casts, summons and source cooldowns matter. |

[Measured boss contacts](../../output/stage1-27477013/strategy-27477013-0552ce0167e9/control.json) use a 900-update observation window with supplied HP and close contact. Eight L5 Blind holders covered 892 updates with zero hits from the W1000 boss. Eight L5 Bash holders covered 894 updates with eight hits. Two L5 Chill holders registered 895 active updates but 30 hits. Fear reached 0.6 seconds on the boss. Skyward Strike recorded no stun in the two-holder boss test. The denominator includes opening time. These contact counts do not predict the win rate of a real team.

## Change one input at a time

In [ten pulse comparisons](../../output/stage1-27477013/experiments/effects-27477013-944c5653ac8a/pulses.csv), a single attacker started at 1,000 ATK against 100 million HP. Each 520-update trial changed only the indicated stat. These are repeated damage inputs before mitigation. W1 used a Goblin and W1000 used an Orc Arch Shaman.

| Effect | Base | Enemy HP ×100 | Attacker ATK ×2 | Waves |
|---|---:|---:|---:|---|
| Flare burn | 150 | 150 | 300 | Both |
| Outlaw bleed | 150 | 150 | 300 | Both |
| Executioner bleed | 100 | 100 | 200 | Both |
| Ruin | 200 | 200 | 400 | Both |
| Poison 5 | 2,000,000 | 200,000,000 | 2,000,000 | W1 |
| Poison 5 | 3 | 3 | 3 | W1000 with artificial HP |

The small W1000 inputs cannot resolve the attenuated Poison fraction. At W > 150 the observed factor is 1.036 raised to the power (150 − W), offsetting the main HP exponent. The [Cursed Mushroom test](../../output/stage1-27477013/experiments/effects-27477013-944c5653ac8a/relay.csv) retained the reduction after a kill. At W1001 a donor with 8.204 × 10¹⁸ HP generated ten inputs of 13,928 at full transfer. The shared stack and reduced boss duration further limit opportunities.

[Status fields](../../output/stage1-27477013/experiments/effects-27477013-944c5653ac8a/effects.json) showed 1.3 seconds of Blind or Bash on both targets. Earthquake fell from 2 to 1 second on the gatekeeper, Fear from 1.2 to 0.6 and Chill from 45% to 22.5%. Shrink 5 still recorded 40% ATK reduction. The separate Shrink Ray skill recorded 10% on the boss and 35% on the ordinary enemy. These describe the first status instance. They cannot establish permanent coverage or a safe first contact.

## Measure the recruited unit

The W999 setup used a supplied last hit to recruit an Orc Veteran through the game. The [W1000 hit table](../../output/stage1-27477013/experiments/effects-27477013-944c5653ac8a/multipliers.csv) covers 1,350 updates with the gatekeeper held in contact and no overtime. Moving the support out of range gave each class its reference. Equipment tests kept a warrior and an archer present.

| Support | Affected hits | Per-hit change | Interpretation |
|---|---:|---:|---|
| Deadeye | 11 / 24 | +15% | Same 24 swings in the control. Total increased 6.875%. |
| High Elf | 12 / 25 slowed | 0% | Remains a fast source of Blind. |
| Arbiter with Seal Assault | 5 / 24 | +5% | Silence lasted 1.5 seconds against the boss versus 3 seconds normally. The control made 25 swings, so total damage fell. |
| Frost Empress with Seal Assault | 0 / 25 | No freeze observed | Freeze lasted 1.5 seconds on the ordinary target. |
| Burning Heart 1 | 25 / 25 | +50% | Reduces paid unit HP. Check survival before buying. |
| Necklace of Unity | 24 / 24 | +8% | Applies to this mixed team. One fewer swing than control. |
| Hunting Mask | 0 / 25 | 0% | No gain on this target. |

## Identify an actual exchange

Only the donor family signature can enter an imprint slot. Promoting an Advanced A to Deadeye gives the unit Deadly Bullet. Feeding it to another character still gives Blind. A Deadeye requires the Ranger branch. It trades High Elf's base range 150 and 1.90 attacks per second for 110 and 0.85. Keep both Blind and Earthquake on the replacement and check whether any benefit to recruited units compensates for fewer contacts.

The expedition report reconstructs the materials from W151 onward on the selected path. It counts level-one, rank-one bodies that were converted into levels for Seraph, left the Seal state unchanged, and had a signature missing from Phantom's full, unchanged hand containing Poison. The first five IDs identify one possible exchange at a time. The level cost is the sum actually gained by Seraph from those bodies. Counting them assumes the observed supply. Changing any action can alter future draws, timing and survival.

The poison table estimates a single pulse from the deployed level and enemy entry HP. It excludes timing, rounding of actual HP loss, boosts, resistance and uptime. It is separate from the measured combat receipts.

On [the observed supply](../../output/stage1-27477013/expeditions/replacement_sources.csv), taking the first five unused donors for one effect could give Phantom Timeless by W153 at a cost of 45 Seraph levels, Blind by W154 for 16, Bash by W182 for 16, Block by W270 for 15 or Chill by W447 for 20. These are separate projections. The alternatives compete for one slot.

## Reproduce the comparisons

Run `python -B -X utf8 -m autobound campaign-report` to rebuild the catalog, applicable poison rows and spare conversions. For a new isolated study use a fresh directory with Slotbound closed and Steam running.

```powershell
$path = Join-Path $PWD ('work/effects-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
pwsh -NoProfile -File .\scripts\Capture.ps1 -Study effects -OutDir $path
if ($LASTEXITCODE) { throw 'Inspect this capture before using its results' }
python -B -X utf8 -m autobound effects $path --archive
```

The [76 conditions](../../lua/studies/Effects/90_study.lua) include contacts at W1 and W1000, one-factor contrasts for enemy HP and owner ATK, an actual W999 recruit after a supplied last hit, and Cursed Mushroom transfers with a supplied stack. Eight follower trials move one support into or out of range. Use High Elf as the control for Deadeye. Arbiter and Frost Empress each carry the first-choice awakening Seal Assault. Four item trials hold a warrior and archer in contact alongside the recruit. Compare no equipment with Necklace of Unity, Burning Heart or Hunting Mask at maximum level. These isolated interventions do not contribute to the continuous-clear count.

## Test a proposed exchange at W1000

The [gatekeeper comparison](../../lua/studies/Counterplay/90_cases.lua) supplies the eight paid actors from [W950](../../lua/studies/Counterplay/supply.json), including recorded positions, levels, choices, traits, equipment and cores. One large intake per actor compresses the original training. Rounding of HP and kill history can differ. The report lists entry attributes that differ from the source. IDs are labels from the original field. Setup forces close contact and last hits against weakened W999 enemies so that four in-game recruits enter W1000. No last hit, position, clock or HP is forced during the measured W1000 battle.

| Condition | Single intervention |
|---|---|
| Keep and repeat | Leave Phantom's Poison 3 and all six High Elves in place |
| Timeless | Give Phantom Timeless 5 in place of Poison 3 |
| Block | Give Phantom Block 5 in place of Poison 3 |
| Deadeye | Use Deadeye in the slot of High Elf #169, which has no awakening. Keep Blind 5 and Earthquake 1. This class choice is made at setup. |
| Heart | Replace Healing Spring 2 with Burning Heart 1 after W999 recruitment. |

The [first launch](../../output/stage1-27477013/experiments/counterplay-27477013-8485da20206e/gate.csv) had different recruit traits on the first control. In the [second launch](../../output/stage1-27477013/experiments/counterplay-27477013-316002ad70cb/gate.csv) a separate W999 setup primed the process. Recruits, assignments and enemy attributes matched. The two controls finished at the same time but first Blind landed on updates 362 and 328, and the followers took seven and four hits. Treat small time differences as exploratory.

| W1000 setup | Battle seconds | Follower attacks | Boss casts | First control update |
|---|---:|---:|---:|---:|
| Keep | 370.91 | 1,902 | 62 | 362 |
| Repeat | 370.91 | 1,902 | 62 | 328 |
| Timeless | 378.07 | 1,190 | 39 | 328 |
| Block | 370.91 | 1,902 | 62 | 328 |
| Deadeye | 369.42 | 1,895 | 62 | 346 |
| Heart | 364.12 | 1,866 | 61 | 328 |

All six won with 7 HP, no paid hits, no deaths and no recorded gaps after the first control. Timeless stopped follower attacks for 9,096 updates across 24 intervals. It delayed the kill despite fewer boss casts. Burning Heart reduced total paid maximum HP from 114,060 to 91,248 and left follower maximum HP at 1,026,367,694,502. Its roughly seven-second gain looks useful after control is stable. This test does not cover an early hit or the cost of losing healing on ordinary waves.

Use a new destination with `-Study counterplay` and run `python -B -X utf8 -m autobound counterplay $path --archive`. Check `controls_repeat`, the source differences and each arm's `matched_entrants` before comparing durations. The latter compares the boss and host assignments, recruits including their gifts, and their initial combat attributes. The adapter checks the paid positions and rejects cross-arm stat changes outside the intended archer swap. The observed stop ticks, successful follower hits, first contact, gaps in Blind/stun/time stop, casts, deaths and base damage help distinguish protection from slower kills. Each treatment has one draw stream. A matched result measures that fight only. None of these trials proves that the changed roster can reach W1000.

## Which bonuses follow a recruit?

The [twelve contacts](../../lua/studies/Synergy/90_follow.lua) measure Orc Veteran basics against a W1000 boss. [Every hit](../../output/stage1-27477013/experiments/synergy-27477013-d6eb16b57429/follower_hits.csv) records the active debuffs, raw dealt damage and the game's faction query, with overtime at one. The denominator is 2,525,839,080 per swing, or 63,145,977,000 for the reference's 25 swings. All contacts last 1,350 updates.

| Condition | Observation | Decision for a follower team |
|---|---|---|
| Abyss, two distinct owners | Grudge for five seconds gave the Abyss owner ×1.20. Six marked follower hits stayed at ×1.00. | Keep both slots for control unless the paid actors matter. |
| Outlaw, one, two or six distinct owners | At 41% HP the paid source returned 100 per 100. At 40% and 39% the results were 100, 115 and 160. The recruit returned 100 throughout. | Four actual low-HP hits rose 15% even in the one-type control. All three sequences had equal damage, so this rise cannot be credited to the Outlaw tiers. |
| Tribe, one versus two distinct owners | The paid source gained eight points of attack speed in percentage terms. The recruit still had no faction bonus and landed 25 hits. | No observed benefit to the recruit. |
| Engineer, one versus two distinct owners | Burning Heart 1 moved from ×1.50 to ×1.60 on all 25 swings. | This equipment bonus did reach the recruit. The extra two classes compete with the control line. |
| Deadeye and Arbiter with Seal Assault | Eleven plain hits, eight at ×1.15, two at ×1.05 and three at ×1.2075. | Total damage rose 3.69% over the out-of-range control, which had one more swing. |
| Both supports and Burning Heart 1 | Three overlapping hits at ×1.81125. Total damage reached ×1.55535 in 24 swings. | Strongest individual hits here. The team still pays the health and slot costs. |

Read the [thresholds](../../output/stage1-27477013/experiments/synergy-27477013-d6eb16b57429/thresholds.csv) separately from the [damage groups](../../output/stage1-27477013/experiments/synergy-27477013-d6eb16b57429/multipliers.csv). Each row of the latter repeats the same whole-window totals for its condition. Only the subgroup counts should be summed. Peak multiplication and complete-window gain answer different questions. The bonus multiplies the incoming attack. It does not make that attack proportional to the target's HP.

The game recruited the same type at W999 from a supplied last hit. Two preliminary captures had mismatched traits or speed. The controlled rerun removed the optional random trait from every recruit before W1000 and verified the original base stats, gift, resulting attack, reach and period. The setup fixes positions, raises allied HP, keeps the target blinded and stunned, and supplies a Grudge trigger or 39% HP in those arms. For the two support arms, it also readies both skills at update 120. This design measures which modifiers reach an actual recruit. It cannot measure normal casting uptime, acquisition or survival. Repeat with `-Study synergy` and `python -B -m autobound synergy $path --archive`.
