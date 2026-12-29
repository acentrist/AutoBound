# Stage 1 equipment

[Shop policy](../../lua/policy/Menus/11_shop.lua) · [IDs, priority and prices](../../output/stage1-27477013/roster/menus.csv) · [Levels and effects](../../output/stage1-27477013/roster/equipment_levels.csv) · [Full catalog](../../output/build-27477013-a7026c71322c/items_stage1.json) · [Combat measurements](../../output/stage1-27477013/expeditions/late_comparisons.csv)

## Buying rule

* Count equipped target cores by ID. The starting contract, temporary passives and the number of choices already made do not complete the set.
* Until all eight targets are equipped, reserve 12 Essence for the next core offer. Spend only the surplus. A shop refresh must use its own free token during this period. Core redraws have separate credits.
* Buy the first eligible, affordable entry below, for a new purchase or an upgrade. Use the displayed discounted price. When the same item appears twice, use the cheaper card, then the first position. Recheck stock and the balance after each purchase.
* With no purchase available, consider one refresh as the first shop action of a wave. Require spendable Essence and a target that can still improve. After the cores are ready, a paid refresh must cost at most 2 and leave enough for the largest eligible next price before discounts. Leave a completed shop alone.
* A full inventory can still take upgrades. An already owned Rapid Fire Manual occupies the targeting slot. No position adjustment, sale or item replacement is required. When an old item takes a slot, keep room for the highest priorities that still fit.

## Fixed eight

Use the first affordable target on the displayed page. Reaching all eight purchase caps takes eight first purchases and nine upgrades for **80 Essence** before discounts or refreshes.

The [per-level export](../../output/stage1-27477013/roster/equipment_levels.csv) covers all 42 items. Its 91 shop rows describe the purchase action, unlock node, base cost and English effect. The 42 bonus rows have no price. They describe the extra effective level from two distinct Engineers for battle items or three for training items. The `scaled_fields` column includes numbers missing from the descriptions, such as the Dummy's 35%, 50% and 65% HP ratios. Regenerate with `python -B -m autobound menus --write` after reviewing the catalog.

| Order | ID | Target | Prices | Reason at maximum level |
|---:|---|---|---|---|
| 1 | 48 | Burning Heart | 10 | +50% basic damage reaches recruits. Paid HP falls 20%. Reserve this slot while locked out by formation safety. |
| 2 | 51 | Decoy Dummy | 4 / 6 | Draws early aggro. Its first hit alerts the team. HP scales with recruits, using a 50% ratio. |
| 3 | 02 | Sturdy Shield | 2 / 3 / 4 | 16% max-HP shield before control lands. Persists for five seconds after the first hit. |
| 4 | 15 | Scatter Scope | 4 / 6 | Cycles ranged targets to spread Blind. +25% basic damage on switching. |
| 5 | 32 | Archer Manual | 3 / 4 / 5 | +15% archer attack speed helps control and Transfer without a reload interval. |
| 6 | 01 | Sturdy Fist | 2 / 3 / 4 | +12% listed basic damage. The gate fight took longer without it. |
| 7 | 44 | Necklace of Unity | 10 | +8%, +16% or +24% damage taken when two, three or four classes hit an enemy. |
| 8 | 14 | Oath Helm | 4 / 6 | The first lethal hit can leave a statue for two seconds and restore 22% max HP. Position-independent insurance. |

**Burning Heart** requires an unlocked item, W101 or later, no current pressure, four followers, a recruiting Seraph with Overlord 3 or higher, and at least four other trained archers carrying both Blind and Earthquake. These are purchase conditions. The item remains in place if followers subsequently fall. Oath Helm is a defensive choice. Its value depends on a lethal hit, and this review does not assume it revives every kind of follower or stacks with every Seraph.

## Other offers

Skip all purchases and upgrades in this table. The effect describes the ordinary maximum level. The reason applies to this Stage 1 strategy. A catalog restriction and a measured result have different weight.

| ID | Item | Effect and decision |
|---|---|---|
| 03 | First Aid | A single 36% heal at 30% HP cannot protect every ally before the first hit. Prefer the opening shield and a response to lethal hits. |
| 04 | Broken Shield | Passes a 12% shield to one other ally on a shield break. Requires both a break and a useful second target. |
| 05 | Hunter’s Lens | +50% on a redirected projectile needs the first target to die in flight. Little value on one long-lived gatekeeper. |
| 06 | Frontline Armor | 20% damage reduction covers just the forwardmost unit. Recruitment and movement can change who is exposed. |
| 07 | Dust Cloak | Stops three ranged basics per ranged ally. Leaves the melee recruits and spell damage uncovered. |
| 08 | Cursed Mushroom | Transfers remaining damage over time after a kill. The roster builds no persistent burn, bleed or poison source. |
| 09 | Vanguard Drum | +55% on the next basic after the first kill. No first kill to exploit on a solo gate. |
| 10 | Ankle Trap | A 1.6 s root on the first moving hit cannot sustain control. The matched ordinary fight was slower. |
| 11 | Healing Spring | 2.5% max HP per second in a local zone. The sampled injured recruits stayed outside. Its position is unreliable for a moving front. |
| 16 | Solitary Oath | A 30% shield requires at most three deployed allies. The mature formation exceeds that. |
| 17 | Ricochet Stone | 80% overkill requires another target, with a listed 2× ATK cap at level two. Two targeting calls did not shorten the matched fight. |
| 18 | Tense String | +65% ranged basic damage costs 25% attack speed. Fewer opportunities for Blind and Earthquake outweigh a small one-fight advantage. |
| 20 | Command Banner | Three seconds of focus every six seconds can undo target cycling. Slower on the matched group. |
| 23 | Overflowing Chalice | Stores 75% overheal as a shield capped at 15% HP, subject to a two-second damage lockout. No dependable frontline overheal. |
| 24 | Guardian Totem | 80% of the highest allied ATK every two seconds can use a recruit, but requires contact with the base line. Zero damage requests on both tested fields. |
| 25 | Guardian Blades | Two blades follow the highest-level ally. The high-level Seraph stands behind the melee line. No measurable gate gain. |
| 27 | Tunnel | Moves one melee ally behind the last foe for one +80% opener. Splitting up recruits can hurt Transfer coverage. |
| 28 | Reaper’s Hourglass | A 30% skill refund after a skill kill every eight seconds has little use on the gate or with passive Seraph skills. |
| 29 | Wooden Watchtower | +100 range and lower targeting priority for one ranged unit requires a tower assignment. The main gate damage comes from recruits. |
| 31 | Warrior Manual | +18% warrior HP protects Phantom alone in the intended formation. |
| 33 | Spearman Manual | +18% spearman ATK. No permanent spearman. |
| 34 | Mage Manual | +15% mage ATK and +12% attack speed. No permanent mage. |
| 35 | Cavalry Manual | +12% cavalry HP and ATK. The selected line has no cavalry. The experimental Hussar showed no clear gate gain from this item. |
| 36 | Duelist Manual | +18% duelist ATK benefits Frankenstein in the six-slot support line. He supplies Engineer synergy and control. Recruits deal the gate damage. |
| 37 | Shield Manual | Warriors take 18% less damage for six seconds after first engagement. Narrower than Sturdy Shield. |
| 38 | Rapid Fire Manual | +120% archer speed for three seconds followed by two seconds of reload. Prefer the continuous spread of Blind from Scatter Scope. |
| 40 | Magic Circle | Local 30% mage cooldown cut and 10% more incoming damage. No permanent mage. |
| 45 | Peddler’s Pack | Supplies two random unowned level-one items for one battle. Can introduce forced movement, a reload or a targeting change. |
| 49 | Rockfall | Delays three rear enemies by two seconds against groups of four or more. Can separate targets, and the observed enemy group changed. |
| 50 | Escape Cloak | Retreat and a 16% shield at 30% HP move a threatened recruit off its target. |
| 52 | Branching Bloom | Adds one 80% skill target. Seraph’s skill is a revival, and a lone boss offers no second target. |
| 53 | Hunting Mask | The listed +25% to the highest-ATK ally did not boost the measured recruit contacts. No gate improvement. |
| 54 | Guardian Golem | Shares 30% of actual healing. The W1001 recruit test left golem stats unchanged, even though Dummy HP rose. |
| 57 | Crossfire Flare | A kill triggers an opposite-range assist every three seconds. It needs a kill and made no material difference in the matched group. |

## What the purchases cost

In a fresh isolated W1–300 run, all eight core slots were occupied at W31. The final target arrived at W51. The [shop receipts](../../output/stage1-27477013/expeditions/shop_purchases.csv) show ten purchases for 41 Essence before then. Each left at least 12 and there were no paid item redraws. The first paid redraw happened on W51. Seven more purchases cost 38, and 58 redraws cost 86. Seven items were maxed at W87. Buying the Heart at W127 completed the set. There were no more shop charges through W300.

All 300 battles ended with 7 base HP. This run took 608.64 s at a 100× target. The game accepted 1,093 ordinary spins, 49 Stone spins and 6,049 individual intakes. The Phantom occupied two slots, leaving room for the recruiter and five other Seraphs. This is one acquisition path. The [policy tests](../../tests/policy/test_menus.py) also cover all 91 purchasable levels, all 256 subsets of the target cores and a contract occupying the eighth slot.

In a [second fresh run](../../output/stage1-27477013/expeditions/continuous_shop.csv), the slots filled on W39. Ban Stamp completed the set on W75. Before that, 13 purchases spent 49 Essence and kept at least 12. The first paid refresh was W76. The remaining four purchases cost 30, with 83 paid refreshes for 124. Seven items were maxed at W92. Burning Heart completed the set on W166, leaving 696 Essence.

## Which effects changed a fight?

The [comparison table](../../output/stage1-27477013/expeditions/late_comparisons.csv) contains supplied single battles. Compare rows within one study and draw label, with the same recruited allies and enemy group. These group IDs summarize the recorded recruits and enemy types, maximum HP, attack and elites. Positions and later random events can still differ. Blank measurements were unavailable. Times below are battle seconds.

* **W1400, gate_remove.** With Spring in slot eight, the gate took 1,216.54 s. Removing Heart raised it to 1,581.63 s (+30%). Removing Fist or Necklace gave 1,281.81 s, Archer Manual 1,274.20 s and Dummy 1,272.12 s. Removing Shield, Scope or Spring changed the time by less than 0.1 s each. The single target offers no switching bonus.
* **Healing.** Spring found a follower in range four times in 421 ticks with four followers. It restored zero HP. Without Shield, all 1,670 samples of injured followers were outside. In a separate W1352 fight with Chalice, none of the 156 injured follower samples were in range either. These are observations at the tested positions.
* **W1352, field_swap.** On the same six enemies, Oath Helm, First Aid, Ricochet Stone and Guardian Totem each took 442.54 s. Tense String reached 436.81 s with one paid death. Command Banner took 462.67 s. Removing the Spring can change the group itself, so its four-enemy row cannot establish an improvement.
* **W1352, field_engineers.** The Helm successfully intervened in four of twelve fights across three lineups. A death followed by a revival contributes to `paid_deaths` even if the unit was alive at settlement. All twelve kept 7 base HP and four followers.

## Equipment and support classes

Two distinct Engineers improve battle equipment beyond its purchase cap. Earlier [recruit contacts](../research/Effects.md#which-bonuses-follow-a-recruit) measured Burning Heart changing from ×1.50 to ×1.60. With Engineer gear, Necklace can award up to 36% against an enemy attacked by four distinct classes. Winged Hussar can charge a team speed buff against a boss. The whole formation changes in these trials, so the timings cannot isolate the contribution of one effect.

| Support changes | W1400 gate s | W1352 mean s | W1352 paid deaths / still dead at settlement |
|---|---:|---:|---:|
| Six Seraphs | 1,216.46 | 468.15 | 0 / 0 |
| Eclipse and Frankenstein | 1,058.12 | 480.86 | 2 / 0 |
| Both plus Winged Hussar | 959.97 | 479.04 | 2 / 0 |

The gate comparison uses `engineer_pair`. The ordinary comparison averages the four `field_engineers` labels per lineup. Three substitutions saved 21.1% on the gate and cost 2.3% on average in those ordinary fights. A fourth substitution with a different Engineer pair reached 941.59 s on the gate but left only two supporting Seraphs. At W1390 the six-Seraph and three-substitution formations saw 69 and 45 enemies respectively, including summons. Their times cannot establish a matched speedup. None of these effects removes the [late growth gap](../research/Speed.md#late-wave-timing).

### Why stop at two replacements?

In one supplied W1300 start, the first two Engineers arrived through regular transfers. At W1372 a Mastery Stone produced a rank-two Hussar. An earlier policy immediately treated him as a retained specialist. A maxed Seraph went into the lead instead. All four followers fell between 169.9 and 177.7 battle seconds and base HP went from 7 to 0. Replaying the intake with the corrected policy kept all five trained support archers and selected the unplanned Hussar as donor. This verifies the decision alone.

The [W1372 comparison](../../output/stage1-27477013/expeditions/engineer_crowd.csv) uses a supplied W1350 roster, the chosen equipment and the same seven enemy types as the failed wave, including two Warg Orcs. All four formations saw the same enemy and follower groups across three draw labels. Starting positions, traits and later rolls can affect the outcome. This study uses fully trained replacements.

| Supports replacing Seraphs | Wins | Mean game s over all three wins | Followers lost |
|---|---:|---:|---:|
| None | 3/3 | 577.07 | 0 |
| Eclipse and Frankenstein | 3/3 | 501.56 | 0 |
| Eclipse and Demolitionist | 3/3 | 514.69 | 0 |
| Eclipse, Frankenstein and Winged Hussar | 2/3 | — | 4 |

The third switch was the fastest of these on the gate, but even a trained Hussar line lost all four followers on label 9557. The [player](Lineup.md#two-engineers-after-w1000) stops at two distinct Engineers and retains five support archers. Use Frankenstein with six support slots. Demolitionist keeps the fifth archer when only five slots are available. This table compares six-slot teams. It does not measure the five-slot case.

### Protecting followers

The [W1372 comparison](../../output/stage1-27477013/expeditions/follower_protection.csv) used a supplied W1350 roster, four Orc Veterans and seven opponents. Each test ran in a detached battle with the normal targeting and damage rules. The two studies had separate launches. Compare within a study and draw label. Even with the same label, the initial positions and later draws can vary.

* **Equipment.** A stress test added Winged Hussar to Eclipse and Frankenstein, leaving four support archers. The fixed eight won with one follower left. Replacing Sturdy Fist with First Aid or Frontline Armor lost all four and the wave. Replacing either Sturdy Fist or Burning Heart with Escape Cloak also lost all four. Both Cloak trials reached the diagnostic cutoff without a result, so their final enemy groups could not be checked. Oath Helm triggered on the second paid fighter in all five trials.
* **Timing.** The same stressed formation kept all four followers with the fixed eight when the input step fell from 3/60 s to 1/60 s during gaps in crowd control. The player keeps five support archers. With Eclipse and Frankenstein, three paired comparisons of the two clocks each ended with four followers and 7 base HP. Mean time with a living enemy neither stunned nor blinded fell from 3.37 to 2.66 battle seconds. Mean wall time was 4.90 and 4.88 seconds respectively. Only two pairs needed the smaller step. These samples do not establish a win rate or a speed gain.

The player retains the existing items. Its [combat clock](../research/Speed.md#experimental-acceleration) checks crowd control and boss Blind separately. Losing all followers can still stall a run. The [console warning](../Player.md#if-a-battle-stops-progressing) leaves the player in control of whether to retry.

### Orc Arch Shaman at W1680

The [W1680 trials](../../output/stage1-27477013/expeditions/shaman_blind.csv) reused the saved formation, equipment and cores in isolated battles at native 3× with accelerated updates. The draw labels reproduce spawn positions. Later draws can differ between launches. The original run did not record individual hits.

With label 9559, the previous clock lost all four Orc Veterans by 519 and 427 battle seconds in two launches. The recruiting Seraph survived both times. All eight lethal hits were area skills that landed without Blind despite at least 84 seconds of stun remaining. Both observations stopped when the last follower fell.

With the boss Blind check, label 9559 won at 7 base HP with zero allied deaths in 78,129.5 battle seconds (687.8 real seconds without rendering). After the first 60 seconds, no sampled update began without Blind. Followers accounted for over 99.99% of recorded boss hit amounts. These amounts include overkill. The other three labels kept all four followers under both clocks through the 660-second observation limit. Only the long trial ran to settlement. Blank cells indicate unavailable or inapplicable measurements.

### Earthquake on the lead

In a five-support run, a trained Seraph went into a new Demolitionist on W1024. The new archer reached Blind 2 and entered W1025 Judgement without Earthquake. The number of archers carrying both marks fell from five to four. All four followers disappeared between 189.6 and 265.8 battle seconds. The wave ended in defeat. The record does not show which attacks killed them.

The [W1025 comparison](../../output/stage1-27477013/expeditions/compact_earthquake.csv) tests the interval before the replacement learns Earthquake. It uses a supplied team with Phantom LV1081, recruiting Seraph LV60272, three trained support Seraphs, Eclipse and Demolitionist with Timeless 1 and Blind 2. Each pair used the same starting roster, four followers and six enemy spawns. Only the lead's Relentless 5 changed to Earthquake 5. The original run's exact traits, follower positions and random draws were unavailable.

Both setups won all four trials at 7 base HP. Earthquake reduced the total time with at least one enemy free of Blind, stun and time stop from 33.49 to 13.59 battle seconds. Active followers at the last sample totaled 14 of 16 with Relentless and 16 of 16 with Earthquake. These results support [training the lead before a five-slot exchange](Lineup.md#two-engineers-after-w1000). They do not establish a win rate.

One run lost base HP on W1326, W1329 and W1337. Each settlement recorded 16 allied deaths. The record lacks individual death order, follower positions and imprint levels. It cannot identify which unit fell first.

The [battle samples](../../output/stage1-27477013/expeditions/lead_earthquake.csv) compare Relentless 5 with [Earthquake on the recruiting Seraph](Lineup.md#earthquake-on-the-recruiting-seraph). Both use a supplied two-Engineer team, Phantom with Chain 5, one Soul Split 5 and four Orc Veterans. Exposure counts battle seconds with at least one living enemy free of Blind, stun and time stop. Detached souls are excluded. Active followers are sampled just before settlement or cutoff. The roster can still list recruits who fell in combat.

| Test | Relentless 5 | Earthquake 5 |
|---|---:|---:|
| W1326–1337 consecutive wins at 7 HP | 12/12 | 12/12 |
| Total battle seconds | 5,564.4 | 5,754.2 |
| Total exposure in battle seconds | 82.1 | 40.4 |
| Front line without Earthquake, four followers still active | 3/6 | 6/6 |
| Front line without Earthquake, wins before cutoff | 4/6 | 6/6 |

Each consecutive series starts with five Legendary W and two Normal D donors. The old policy converted all seven. The new policy used the five W donors to replace Relentless and upgrade Earthquake. Both carried the roster forward through the same doors with no further spins. W1330 alone accounts for most of the exposure difference. Individual fights can take longer.

The six paired stress tests remove Earthquake from Phantom and Frankenstein while retaining both bodies and the Engineer bonus. Two W1337 controls reached the observation limit with no active followers. Their outcomes are unknown. Three additional tests with Earthquake 1 on the lead kept four followers. These detached tests measure a risk under reduced control. They cannot establish the cause of the recorded defeat or a win rate from W1.

Two [training runs](../../output/stage1-27477013/expeditions/lead_training.csv) included ordinary spins, Hammer, Nudge and individual absorption. Each started from a separate supplied formation with the other roles trained. The harness used fixed draw labels and restored starting positions before each battle. It omitted Stones and shopping and favored gold at doors.

* W1251–1291 started with Relentless 5. Across 246 spins and 965 absorptions, the five Legendary W donors arrived on W1252, W1260, W1276, W1283 and W1291. The next objective returned to support.
* W1326–1337 started with a single Legendary W supplied before combat. Another arrived on W1335 during 72 spins and 278 absorptions. The lead finished at Earthquake 2.

Both runs kept 7 base HP and four active followers through every fight. Neither recorded an allied death.
